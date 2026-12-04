"""考古題例句的 AI 語音（美國腔女聲 af_heart，開源 Kokoro，Apache-2.0）。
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
    ex = json.loads((data / 'v7000_ex.json').read_text('utf-8'))
    return sorted({e[1] for v in ex.values() for e in v if len(e) > 1 and e[1].strip()})


def main():
    data = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'data')
    minutes = float(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 50
    out = data / 'exsay'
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
