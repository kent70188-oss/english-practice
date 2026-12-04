"""試聽：用 Kokoro（開源 AI 語音，Apache-2.0）把幾句考古題例句錄成美國腔、英國腔各兩種聲音。"""
import subprocess, sys, pathlib
import numpy as np, soundfile as sf
from kokoro import KPipeline

OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'tts-samples'); OUT.mkdir(parents=True, exist_ok=True)
SENTS = [
    "Today, tea can be drunk at any time of the day, and accounts for over two-fifths of all beverages consumed in Britain, with the exception of water.",
    "Then as commercial air travel became popular in the 1950s and airplanes began flying higher and faster, three planes mysteriously broke apart in midair.",
    "Weinstein is not alone in his treatment of sports injury, but the specific advice can differ from specialist to specialist.",
]
VOICES = {'a': [('af_heart', '美國腔-女聲'), ('am_michael', '美國腔-男聲')], 'b': [('bf_emma', '英國腔-女聲'), ('bm_george', '英國腔-男聲')]}
gap = np.zeros(int(24000 * 0.8), dtype=np.float32)
for lang, vs in VOICES.items():
    pipe = KPipeline(lang_code=lang)
    for v, name in vs:
        parts = []
        for s in SENTS:
            for _, _, audio in pipe(s, voice=v, speed=1.0):
                parts.append(np.asarray(audio, dtype=np.float32))
            parts.append(gap)
        wav = OUT / f'{name}.wav'
        sf.write(wav, np.concatenate(parts), 24000)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(wav), '-ac', '1', '-b:a', '64k', str(OUT / f'{name}.mp3')], check=True)
        wav.unlink()
        print('ok', name)
