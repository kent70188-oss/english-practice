"""例句的 AI 語音（考古題、教學、場景單字、情境對話、今日名言和由來）（美國腔女聲 af_heart，開源 Kokoro，Apache-2.0）。
把 data/v7000_ex.json 的每一句錄成 data/exsay/<編號>.mp3，index.json 記錄已經錄好的編號。
編號 = 句子 UTF-8 的 FNV-1a 64 位元雜湊（App 的 ui.js exId() 算法一樣）。
有時間限制：錄到時間就先存檔離開，下次從沒錄過的句子繼續。
用法：python web_ex_audio.py data [--check] [--minutes 50]"""
import json, pathlib, subprocess, sys, time

VOICE = 'af_heart'


def ex_id(s):
    h = 0xcbf29ce484222325
    for b in s.encode('utf-8'):
        h ^= b
        h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return f'{h:016x}'


def sentences(data):
    """要錄的句子：考古題例句、教學例句（含句子複習）、場景單字的生活例句。"""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from core import gzjson

    ex = gzjson.read(data / 'v7000_ex.json')
    out = {e[1] for v in ex.values() for e in v if len(e) > 1 and e[1].strip()}
    ren = pathlib.Path(__file__).resolve().parent.parent / 'renderer'
    try:
        for c in json.loads((ren / 'lessons.json').read_text('utf-8'))['cats']:
            for l in c['lessons']:
                for pt in l.get('points', []):
                    out.update(e[0] for e in pt.get('ex', []) if e and e[0].strip())
    except FileNotFoundError:
        pass
    try:
        for sc in json.loads((ren / 'scenes.json').read_text('utf-8'))['scenes']:
            out.update(w['x'][0] for w in sc['words'] if w.get('x'))
    except FileNotFoundError:
        pass
    try:
        for d in json.loads((ren / 'dialogs.json').read_text('utf-8'))['dialogs']:
            out.update(st['en'] for st in d['steps'])
    except FileNotFoundError:
        pass
    try:
        out.update(x['say'] for x in json.loads((ren / 'drills.json').read_text('utf-8'))['num']['items'])
    except FileNotFoundError:
        pass
    try:
        for x in json.loads((ren / 'wordspace.json').read_text('utf-8'))['words']:
            out.update(e[0].replace('{', '').replace('}', '') for e in x.get('ex', []) if e and e[0].strip())
    except FileNotFoundError:
        pass
    # 今日名言和它的由來（quotes.js、quotes_story.js 是 JS 模組，用 node 讀出句子）
    try:
        import subprocess as sp
        js = "Promise.all([import('./quotes.js'), import('./quotes_story.js')]).then(([q, s]) => console.log(JSON.stringify([...q.QUOTES.map((x) => x.q), ...Object.values(s.STORIES).flatMap((x) => x.s.map((y) => y[0]))])))"
        r = sp.run(['node', '--input-type=module', '-e', js], cwd=ren, capture_output=True, text=True, timeout=60)
        out.update(t for t in json.loads(r.stdout) if t.strip())
    except Exception as e:  # noqa: BLE001
        print('讀不到名言：', e)
    # 先錄短的（教學、場景的生活例句比考古題短很多，很快就能全部錄完）
    return sorted(out, key=lambda t: (len(t) > 80, t))


def main():
    data = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'data')
    minutes = float(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 50
    # 錄音放在音檔倉庫 english-practice-media（主倉庫網站空間不夠）：那邊的自動工作用 --out 指定資料夾
    out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else data / 'exsay'
    out.mkdir(parents=True, exist_ok=True)
    idx_p = out / 'index.json'
    done = set(json.loads(idx_p.read_text())) if idx_p.exists() else set()
    todo = [s for s in sentences(data) if ex_id(s) not in done or not (out / f'{ex_id(s)}.mp3').exists()]
    print(f'例句語音：已錄 {len(done)}，還沒錄 {len(todo)}')
    if '--check' in sys.argv:
        sys.exit(0 if todo else 3)
    if not todo:
        return
    import numpy as np, soundfile as sf
    from kokoro import KPipeline
    pipe = KPipeline(lang_code='a')
    end = time.time() + minutes * 60
    tmp = out / '_tmp.wav'
    n = 0
    for s in todo:
        if time.time() > end:
            break
        i = ex_id(s)
        try:
            parts = [np.asarray(a, dtype=np.float32) for _, _, a in pipe(s, voice=VOICE, speed=1.0)]
            if not parts:
                continue
            pad = np.zeros(int(24000 * 0.15), dtype=np.float32)
            sf.write(tmp, np.concatenate([pad, *parts, pad]), 24000)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(tmp), '-ac', '1', '-ar', '24000', '-b:a', '32k', str(out / f'{i}.mp3')], check=True)
            done.add(i)
            n += 1
        except Exception as e:  # 單句失敗就跳過，App 會改用手機語音
            print('失敗', s[:60], e)
        if n and n % 100 == 0:
            idx_p.write_text(json.dumps(sorted(done)))
            print(f'… {n} 句')
    tmp.unlink(missing_ok=True)
    idx_p.write_text(json.dumps(sorted(done)))
    print(f'這次錄了 {n} 句，共 {len(done)} 句')


if __name__ == '__main__':
    main()
