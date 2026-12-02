"""單字真人錄音清理：去掉開頭結尾的「啪」聲、低頻嗡嗡聲、背景沙沙聲，修補爆音，音量統一。
用法：python clean_word_audio.py <資料夾>        清理資料夾裡全部 mp3（做過的會記在 .cleaned.json，不會重做）
      在程式裡：clean(輸入檔, 輸出檔)"""
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VER = 1


def _stats(src):
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(src), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"max_volume:\s*(-?[\d.]+) dB", r)
    return float(m.group(1)) if m else 0.0


def clean(src, dst):
    peak = _stats(src)
    af = [
        "aresample=44100",
        "adeclip" if peak > -0.3 else None,          # 錄音時爆音（波形被削平）→ 補回來
        "highpass=f=70",                              # 低頻嗡嗡聲、喇叭碰到的低頻
        "lowpass=f=10000",                            # 高頻嘶嘶聲
        "afftdn=nr=8:nf=-50:tn=1",                    # 輕微降噪（太強會把子音吃掉，所以只降一點）
        "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.03,"
        "areverse,silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.05,areverse",
        "afade=t=in:d=0.015,areverse,afade=t=in:d=0.04,areverse",  # 頭尾淡入淡出，不會「啪」一聲
        "loudnorm=I=-18:TP=-1.5:LRA=11",              # 每個字音量差不多
        "aresample=22050",
    ]
    tmp = Path(str(dst) + ".tmp.mp3")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-af", ",".join(x for x in af if x),
                    "-ac", "1", "-b:a", "56k", str(tmp)], check=True)
    tmp.replace(dst)


def main(folder):
    d = Path(folder)
    done_f = d / ".cleaned.json"
    done = json.loads(done_f.read_text("utf-8")) if done_f.exists() else {}
    todo = [f for f in sorted(d.glob("*.mp3")) if done.get(f.name) != VER]
    print(f"要清理 {len(todo)} 個檔案")

    def one(f):
        try:
            clean(f, f)
            return f.name
        except Exception as e:
            print("  失敗", f.name, e)

    with ThreadPoolExecutor(8) as ex:
        for k, name in enumerate(ex.map(one, todo), 1):
            if name:
                done[name] = VER
            if k % 500 == 0:
                print(f"  {k}/{len(todo)}", flush=True)
    done_f.write_text(json.dumps(done, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print("完成")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/words")
