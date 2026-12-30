"""例句的 AI 語音（考古題、教學、場景單字、情境對話、今日名言和由來）（美國腔女聲 af_heart，開源 Kokoro，Apache-2.0）。
把 data/v7000_ex.json 的每一句錄成 data/exsay/<編號>.mp3，index.json 記錄已經錄好的編號。
編號 = 句子 UTF-8 的 FNV-1a 64 位元雜湊（App 的 ui.js exId() 算法一樣）。
有時間限制：錄到時間就先存檔離開，下次從沒錄過的句子繼續。
課程原始碼在私人倉庫，自動工作讀不到：上線時（publish.sh）用 --export 把要錄的英文句子寫進 data/say.json，自動工作讀那份。
用法：python web_ex_audio.py data [--check] [--minutes 50]
      python web_ex_audio.py data --export
      python web_ex_audio.py data --news --out newssay   每日時事（news.json、wordspace.json 的 news），只留最近幾天；
      這時 index.json 是 {編號: 最後一次出現的日期}，App 等一篇全部錄好才顯示"""
import datetime, json, pathlib, re, subprocess, sys, time

VOICE = 'af_heart'


def ex_id(s):
    h = 0xcbf29ce484222325
    for b in s.encode('utf-8'):
        h ^= b
        h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return f'{h:016x}'


HAVE = (pathlib.Path(__file__).resolve().parent.parent / 'renderer/wordspace.json').exists()  # 這台有沒有課程原始碼


def say(data, k):
    """上線時存好的句子。讀不到就停，不可以當成沒有句子（會把錄好的時事語音清掉）"""
    v = json.loads((data / 'say.json').read_text('utf-8'))[k]
    if not v:
        sys.exit(f'data/say.json 的 {k} 是空的')
    return v


def sentences(data):
    """要錄的句子：考古題例句、教學例句（含句子複習）、場景單字的生活例句。"""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from core import gzjson

    ex = gzjson.read(data / 'v7000_ex.json')
    out = {e[1] for v in ex.values() for e in v if len(e) > 1 and e[1].strip()}
    if not HAVE:
        return sorted(out | set(say(data, 'ex')), key=lambda t: (len(t) > 80, t))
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
    try:  # 學習路線：例句、答案、聽力題（App 唸的字串要一樣，算法同 path.js）
        for u in json.loads((ren / 'path.json').read_text('utf-8'))['units']:
            for l in u['lessons']:
                for x in l['pages'] + l['rv']:
                    says = [r[0] for c in x.get('cards', []) for r in c] + [x.get('ans', ''), x.get('say', '')]
                    says += [a + '.' for a in x['a']] if x['k'] == 'o' else [x['a']] if x['k'] == 'w' else [x['en'].replace('____', x['a']) if '____' in x['en'] else x['a']] if x['k'] == 'q' else []
                    says = [re.sub(r'^.* → |\*\*', '', s) for s in says]
                    out.update(s for s in says if re.search(r'^[A-Z].* .*[.]$', s))
    except FileNotFoundError:
        pass
    try:  # 教學頁重點摘要的例句
        import subprocess as sp
        r = sp.run(['node', '--input-type=module', '-e', "import('./summary.js').then((m) => console.log(JSON.stringify(m.summarySays())))"], cwd=ren, capture_output=True, text=True, timeout=60)
        out.update(json.loads(r.stdout))
    except Exception as e:  # noqa: BLE001
        print('讀不到重點摘要：', e)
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


def news_sentences(data):
    """每天會換的內容：整篇時事（標題、每一句）、自己寫的短篇（每一句、今天的表達、例句）。依文章順序，新的先錄"""
    items = json.loads((data / 'news.json').read_text('utf-8'))['items'] if (data / 'news.json').exists() else []
    out = [t for n in sorted(items, key=lambda n: n['date'], reverse=True) for t in (n['title'], *(l['en'] for l in n['lines']))]
    if not HAVE:
        return list(dict.fromkeys(t.strip() for t in out + say(data, 'news') if re.search('[A-Za-z]', t)))
    ren = pathlib.Path(__file__).resolve().parent.parent / 'renderer'
    for n in json.loads((ren / 'wordspace.json').read_text('utf-8')).get('news', []):
        out += [n['exp'].split(' / ')[0], n['ex'][0].replace('{', '').replace('}', ''), *(x[0] for x in n.get('story', []))]
    return list(dict.fromkeys(t.strip() for t in out if re.search('[A-Za-z]', t)))


CLAUSE = re.compile(r' (?=(?:but|so|because|which|who|when|while|where|although|though|if|unless|until|after|before|since)\b)', re.I)
PREP = re.compile(r' (?=(?:and|that|with|without|through|from|to|by)\b)', re.I)


def breathe(text, most=110, least=40):
    """太長、中間沒有標點的一段：在子句開頭加逗號，唸的時候會停一下（使用者 2026-12-29：太長的句子記得斷句）。
    不到 160 字母的不在 and、介系詞前面斷，會把片語切開"""
    out = []
    for seg in re.split(r'(?<=[,;:.!?—])(?=\s)', text):
        while len(seg) > most:
            at = []
            for rx in (CLAUSE, PREP) if len(seg) > 160 else (CLAUSE,):
                at = at or [m.start() for m in rx.finditer(seg) if least <= m.start() <= len(seg) - least]
            if not at:
                break
            best = min(at, key=lambda i: abs(i - min(len(seg) / 2, most * .8)))
            out.append(seg[:best] + ',')
            seg = seg[best:]
        out.append(seg)
    return ''.join(out)


def main():
    data = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'data')
    if '--export' in sys.argv:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
        from core import gzjson
        old = {e[1] for v in gzjson.read(data / 'v7000_ex.json').values() for e in v if len(e) > 1}
        items = json.loads((data / 'news.json').read_text('utf-8'))['items'] if (data / 'news.json').exists() else []
        art = {t.strip() for n in items for t in (n['title'], *(l['en'] for l in n['lines']))}
        d = {'ex': [s for s in sentences(data) if s not in old], 'news': [s for s in news_sentences(data) if s not in art]}
        (data / 'say.json').write_text(json.dumps(d, ensure_ascii=False, separators=(',', ':')), 'utf-8')
        return print('要錄的句子', len(d['ex']), len(d['news']))
    minutes = float(sys.argv[sys.argv.index('--minutes') + 1]) if '--minutes' in sys.argv else 50
    # 錄音放在音檔倉庫 english-practice-media（主倉庫網站空間不夠）：那邊的自動工作用 --out 指定資料夾
    out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else data / 'exsay'
    out.mkdir(parents=True, exist_ok=True)
    idx_p = out / 'index.json'
    news, today = '--news' in sys.argv, datetime.date.today()
    seen = json.loads(idx_p.read_text()) if idx_p.exists() else {}
    done, want = set(seen), news_sentences(data) if news else sentences(data)

    def save():
        if not news:
            return idx_p.write_text(json.dumps(sorted(done)))
        now = {ex_id(s) for s in want}
        keep = {i: today.isoformat() if i in now else seen[i] for i in sorted(done) if i in now or seen.get(i, '') >= (today - datetime.timedelta(2)).isoformat()}
        idx_p.write_text(json.dumps(keep, separators=(',', ':')))
        for f in out.glob('*.mp3'):  # 過期的晚兩天才刪：手機的離線清單可能還沒更新
            if f.stem not in keep:
                f.unlink()

    todo = [s for s in want if ex_id(s) not in done or not (out / f'{ex_id(s)}.mp3').exists()]
    print(f'{"時事" if news else "例句"}語音：已錄 {len(done)}，還沒錄 {len(todo)}')
    if '--check' in sys.argv:
        sys.exit(0 if todo else 3)
    if not todo:
        return save() if news else None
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
            parts = [np.asarray(a, dtype=np.float32) for _, _, a in pipe(breathe(s), voice=VOICE, speed=1.0)]
            if not parts:
                continue
            pad = np.zeros(int(24000 * 0.15), dtype=np.float32)
            sf.write(tmp, np.concatenate([pad, *parts, pad]), 24000)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(tmp), '-ac', '1', '-ar', '24000', '-b:a', '24k' if news else '32k', str(out / f'{i}.mp3')], check=True)
            done.add(i)
            n += 1
        except Exception as e:  # 單句失敗就跳過，App 會改用手機語音
            print('失敗', s[:60], e)
        if n and n % 100 == 0:
            save()
            print(f'… {n} 句')
    tmp.unlink(missing_ok=True)
    save()
    print(f'這次錄了 {n} 句，共 {len(done)} 句')


if __name__ == '__main__':
    main()
