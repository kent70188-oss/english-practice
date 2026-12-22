"""打包電腦版：產生 release/英文練習_v<版本>.zip（跟以前發布的格式一樣）
用法：python tools/package.py [輸出資料夾，預設 ../release]
- 版本號在 core/version.py；發布前記得改版本號，並把 README「下一版（尚未發布）」改成該版本的更新內容。
- 不要搬移或刪除 release 資料夾裡的舊版本；打包好的 zip 也放到 GitHub 倉庫的 releases 分支（見 MAINTAINING.md）。"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT.parent / "release"
out_dir.mkdir(parents=True, exist_ok=True)
ver = re.search(r'"([\d.]+)"', (ROOT / "core" / "version.py").read_text("utf-8")).group(1)
dst = out_dir / f"英文練習_v{ver}.zip"
if dst.exists():
    sys.exit(f"{dst.name} 已經存在：請先在 core/version.py 改新的版本號（舊版本不要刪）")

TPL = ROOT / "release-template"
files = []
for p in ["app.py", "icon.ico", "installer_gui.py", "requirements.txt", "README.md", ".gitignore", "data/dict.sqlite", "tools/build_dict.py"]:
    files.append(ROOT / p)
files += sorted((ROOT / "core").glob("*.py")) + [ROOT / "core" / "official.json"]
files += sorted(p for p in (ROOT / "renderer").iterdir() if p.is_file() and p.suffix in (".js", ".html", ".css", ".json"))
files += sorted(p for p in (ROOT / "renderer" / "vendor").rglob("*") if p.is_file())

with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        if not f.exists():
            sys.exit(f"缺檔案：{f.relative_to(ROOT)}")
        z.write(f, "英文練習/app/" + f.relative_to(ROOT).as_posix())
    for f in ["一鍵安裝_Windows.bat", "解除安裝_Windows.bat"]:
        z.write(TPL / f, "英文練習/" + f)
    readme = (TPL / "請先讀我.txt").read_text("utf-8")
    readme = re.sub(r"^英文練習 v[\d.]+", f"英文練習 v{ver}", readme, count=1)
    z.writestr("英文練習/請先讀我.txt", readme)
print(f"打包完成：{dst}（{len(files) + 3} 個檔案，{dst.stat().st_size // 1024} KB）")
