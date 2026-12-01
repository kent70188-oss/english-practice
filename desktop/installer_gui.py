"""英文練習（舊名：英文歷屆考題） — 圖形化一鍵安裝程式

由「一鍵安裝_Windows.bat」啟動。
已經安裝過時會直接在背景更新（不跳出安裝視窗），更新完自動開啟軟體；出錯時才顯示安裝視窗。
要解除安裝，執行「解除安裝_Windows.bat」（會開啟安裝視窗）。
會把程式安裝到 %USERPROFILE%\\EnglishPastExams：
  app\\   程式檔案
  venv\\  Python 執行環境（放在使用者資料夾根目錄，避開 OneDrive 同步與 Microsoft Store 版 Python 的 AppData 轉向問題）
並在桌面、開始選單建立捷徑。
"""
import hashlib
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import traceback
import webbrowser
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
try:
    from core.version import APP_NAME, VERSION
except Exception:  # noqa: BLE001
    APP_NAME, VERSION = "英文練習", "?"

IS_WIN = sys.platform == "win32"
HOME = Path(os.environ.get("USERPROFILE") or Path.home()) / "EnglishPastExams"
APP_DIR = HOME / "app"
VENV = HOME / "venv"
VPY = VENV / ("Scripts/python.exe" if IS_WIN else "bin/python")
VPYW = VENV / ("Scripts/pythonw.exe" if IS_WIN else "bin/python")
LOG = HOME / "install.log"
NO_WINDOW = 0x08000000 if IS_WIN else 0  # 執行子程式時不要跳出黑色視窗
WEBVIEW2_URL = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"
SHORTCUT = f"{APP_NAME}.lnk"
OLD_SHORTCUTS = ["英文歷屆考題.lnk"]  # 舊版名稱（3.7.2 以前）：更新時換成新名稱的捷徑


class InstallError(Exception):
    pass


def run(cmd, log, check=True, cwd=None):
    """執行指令並把輸出逐行交給 log"""
    log(f"$ {' '.join(str(c) for c in cmd)}", detail=True)
    p = subprocess.Popen([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=cwd,
                         creationflags=NO_WINDOW, text=True, encoding="utf-8", errors="replace",
                         env={**os.environ, "PYTHONIOENCODING": "utf-8", "PIP_DISABLE_PIP_VERSION_CHECK": "1"})
    lines = []
    for line in p.stdout:
        line = line.rstrip()
        if line:
            lines.append(line)
            log(line, detail=True)
    p.wait()
    if check and p.returncode != 0:
        raise InstallError("\n".join(lines[-12:]) or f"指令失敗（代碼 {p.returncode}）")
    return p.returncode, lines


def installed_version():
    try:
        return (HOME / "version.txt").read_text("utf-8").strip()
    except Exception:  # noqa: BLE001
        return None


def has_webview2():
    if not IS_WIN:
        return True
    import winreg

    guid = r"{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    keys = [
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{guid}"),
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{guid}"),
        (winreg.HKEY_CURRENT_USER, rf"Software\Microsoft\EdgeUpdate\Clients\{guid}"),
    ]
    for root, key in keys:
        try:
            with winreg.OpenKey(root, key) as k:
                v, _ = winreg.QueryValueEx(k, "pv")
                if v and v != "0.0.0.0":
                    return True
        except OSError:
            continue
    return False


def powershell(script, env, log):
    run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script], log) if IS_WIN else None


SHORTCUT_PS = r"""
$ws = New-Object -ComObject WScript.Shell
$desk = [Environment]::GetFolderPath('Desktop')
$dirs = @([Environment]::GetFolderPath('Programs'))
$hadOld = $false
foreach ($old in ($env:EPE_OLD -split '\|')) {
  if (-not $old) { continue }
  if (Test-Path (Join-Path $desk $old)) { $hadOld = $true }
  foreach ($d in @($desk, [Environment]::GetFolderPath('Programs'))) { $p = Join-Path $d $old; if (Test-Path $p) { Remove-Item $p -Force } }
}
if ($env:EPE_DESKTOP -eq '1' -or ($env:EPE_DESKTOP -eq 'keep' -and ($hadOld -or (Test-Path (Join-Path $desk $env:EPE_NAME))))) { $dirs += $desk }
foreach ($dir in $dirs) {
  if (-not $dir) { continue }
  $s = $ws.CreateShortcut((Join-Path $dir $env:EPE_NAME))
  $s.TargetPath = $env:EPE_TARGET
  $s.Arguments = '"' + $env:EPE_SCRIPT + '"'
  $s.WorkingDirectory = $env:EPE_WORKDIR
  $s.IconLocation = $env:EPE_ICON
  $s.Description = $env:EPE_DESC
  $s.Save()
}
"""

# 更新前先關掉正在執行的軟體，不然檔案（例如字典）被占用會無法覆蓋
CLOSE_APP_PS = r"""
Get-CimInstance Win32_Process -Filter "Name like 'python%'" | Where-Object { $_.CommandLine -and $_.CommandLine -like ('*' + $env:EPE_APPPY + '*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
"""

REMOVE_SHORTCUTS_PS = r"""
foreach ($dir in @([Environment]::GetFolderPath('Programs'), [Environment]::GetFolderPath('Desktop'))) {
  $p = Join-Path $dir $env:EPE_NAME
  if (Test-Path $p) { Remove-Item $p -Force }
}
"""


def ps_env(extra):
    os.environ.update(extra)


# ---------- 安裝步驟 ----------
STEPS = [
    ("copy", "複製程式檔案"),
    ("venv", "建立執行環境"),
    ("pip", "下載並安裝套件（需要網路，約 1～3 分鐘）"),
    ("check", "檢查元件"),
    ("shortcut", "建立捷徑"),
]


def install(log, step, desktop=True):
    HOME.mkdir(parents=True, exist_ok=True)
    if sys.version_info < (3, 9):
        raise InstallError(f"Python 版本太舊（{sys.version.split()[0]}），請安裝 Python 3.12。")

    step("copy")
    if SRC.resolve() != APP_DIR.resolve():
        if APP_DIR.exists():
            if IS_WIN:
                ps_env({"EPE_APPPY": str(APP_DIR / "app.py")})
                run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", CLOSE_APP_PS], log, check=False)
            shutil.rmtree(APP_DIR, ignore_errors=True)
        shutil.copytree(SRC, APP_DIR, ignore=shutil.ignore_patterns("__pycache__", "tests", ".venv", "node_modules", "*.pyc"), dirs_exist_ok=True)
    log(f"程式檔案已複製到 {APP_DIR}")

    step("venv")
    fresh = False
    ok = VPY.exists() and run([VPY, "-m", "pip", "--version"], log, check=False)[0] == 0
    if not ok:
        if VENV.exists():
            shutil.rmtree(VENV, ignore_errors=True)
        base = getattr(sys, "_base_executable", None) or sys.executable
        base = str(base).replace("pythonw.exe", "python.exe")
        run([base, "-m", "venv", VENV], log)
        fresh = True
        if not VPY.exists():
            raise InstallError(f"建立執行環境失敗：找不到 {VPY}")
        log("執行環境建立完成")
    else:
        log("沿用現有的執行環境")

    step("pip")
    req_hash = hashlib.sha256((APP_DIR / "requirements.txt").read_bytes()).hexdigest()
    stamp = HOME / "requirements.sha256"
    same = fresh is False and stamp.exists() and stamp.read_text("utf-8").strip() == req_hash
    if same and run([VPY, "-c", "import webview, requests, truststore"], log, check=False)[0] == 0:
        log("套件沒有變動，略過下載")
        code, lines = 0, []
    else:
        code, lines = run([VPY, "-m", "pip", "install", "-r", APP_DIR / "requirements.txt"], log, check=False)
    if code == 0:
        stamp.write_text(req_hash, "utf-8")
    if code != 0:
        tail = "\n".join(lines[-8:])
        hint = "請確認網路連線後再試一次。" if any(w in tail for w in ("NewConnectionError", "Max retries", "getaddrinfo", "timed out")) else ""
        raise InstallError(f"安裝套件失敗。{hint}\n\n{tail}")

    step("check")
    run([VPY, "-c", "import webview, requests, truststore; print('ok')"], log)
    if not has_webview2():
        log("⚠ 這台電腦沒有 Microsoft Edge WebView2，軟體畫面需要它。安裝完成後會開啟下載頁面。", warn=True)

    step("shortcut")
    if IS_WIN:
        ps_env({"EPE_NAME": SHORTCUT, "EPE_TARGET": str(VPYW), "EPE_SCRIPT": str(APP_DIR / "app.py"), "EPE_WORKDIR": str(APP_DIR),
                "EPE_ICON": str(APP_DIR / "icon.ico"), "EPE_DESC": f"{APP_NAME} v{VERSION}", "EPE_DESKTOP": desktop if desktop == "keep" else ("1" if desktop else "0"),
                "EPE_OLD": "|".join(n for n in OLD_SHORTCUTS if n != SHORTCUT)})
        powershell(SHORTCUT_PS, None, log)
        log("已更新捷徑" if desktop == "keep" else "已建立桌面與開始選單捷徑" if desktop else "已建立開始選單捷徑")
    (HOME / "version.txt").write_text(VERSION, "utf-8")


def uninstall(log):
    if IS_WIN:
        for name in [SHORTCUT, *OLD_SHORTCUTS]:
            ps_env({"EPE_NAME": name})
            powershell(REMOVE_SHORTCUTS_PS, None, log)
    shutil.rmtree(HOME, ignore_errors=True)
    if HOME.exists():
        raise InstallError("有些檔案正在使用中，請先關閉「英文練習」再試一次。")
    log("已移除程式與捷徑（成績紀錄仍保留在電腦中）")


def launch():
    target = VPYW if VPYW.exists() else VPY
    subprocess.Popen([str(target), str(APP_DIR / "app.py")], cwd=str(APP_DIR), creationflags=NO_WINDOW | (0x00000008 if IS_WIN else 0))


# ---------- 圖形介面 ----------
def auto_update():
    """已安裝過：直接在背景更新，不顯示視窗；完成後開啟軟體。失敗時回傳錯誤訊息。"""
    lines = []

    def log(msg, detail=False, warn=False):
        lines.append(msg)

    try:
        install(log, lambda k: log(f"== {k}"), desktop="keep")
    except Exception as e:  # noqa: BLE001
        lines.append(traceback.format_exc())
        _write_log(lines)
        return str(e)
    _write_log(lines)
    launch()
    return None


def _write_log(lines):
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"\n==== 自動更新到 {VERSION} ====\n" + "\n".join(lines) + "\n")
    except Exception:  # noqa: BLE001
        pass


def gui(error=None):
    import tkinter as tk
    from tkinter import messagebox, ttk

    GREEN, BG, INK, MUTED = "#1f6f63", "#f6f4ef", "#1e2629", "#6b7377"
    FONT = "Microsoft JhengHei UI" if IS_WIN else "Noto Sans CJK TC"

    root = tk.Tk()
    root.title(f"{APP_NAME} v{VERSION} 安裝程式")
    root.configure(bg=BG)
    root.resizable(False, False)
    try:
        root.iconbitmap(str(SRC / "icon.ico"))
    except Exception:  # noqa: BLE001
        pass
    w, h = 600, 520
    root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+{(root.winfo_screenheight() - h) // 3}")

    head = tk.Frame(root, bg=GREEN, height=96)
    head.pack(fill="x")
    head.pack_propagate(False)
    tk.Label(head, text=APP_NAME, bg=GREEN, fg="white", font=(FONT, 22, "bold")).place(x=28, y=16)
    tk.Label(head, text=f"版本 {VERSION}・國中會考／基測・高中學測／指考 英文歷屆試題", bg=GREEN, fg="#d6ebe6", font=(FONT, 10)).place(x=30, y=60)

    body = tk.Frame(root, bg=BG, padx=28, pady=16)
    body.pack(fill="both", expand=True)
    old = installed_version()
    intro = f"已安裝版本 {old}，按「更新」會換成 {VERSION}，成績紀錄會保留。" if old else "按「開始安裝」，程式會自動完成所有步驟並建立桌面捷徑。"
    tk.Label(body, text=intro, bg=BG, fg=INK, font=(FONT, 10), anchor="w", justify="left", wraplength=540).pack(fill="x")
    tk.Label(body, text=f"安裝位置：{HOME}", bg=BG, fg=MUTED, font=(FONT, 9), anchor="w").pack(fill="x", pady=(4, 8))

    desktop_var = tk.BooleanVar(value=True)
    open_var = tk.BooleanVar(value=True)
    opts = tk.Frame(body, bg=BG)
    opts.pack(fill="x")
    for text, var in (("建立桌面捷徑", desktop_var), ("安裝完成後開啟軟體", open_var)):
        tk.Checkbutton(opts, text=text, variable=var, bg=BG, activebackground=BG, font=(FONT, 10)).pack(side="left", padx=(0, 16))

    steps_box = tk.Frame(body, bg="white", highlightbackground="#e3ded4", highlightthickness=1, padx=14, pady=8)
    steps_box.pack(fill="x", pady=12)
    step_labels = {}
    for key, text in STEPS:
        row = tk.Frame(steps_box, bg="white")
        row.pack(fill="x", pady=2)
        icon = tk.Label(row, text="○", width=2, bg="white", fg=MUTED, font=(FONT, 11))
        icon.pack(side="left")
        tk.Label(row, text=text, bg="white", fg=INK, font=(FONT, 10), anchor="w").pack(side="left")
        step_labels[key] = icon

    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:  # noqa: BLE001
        pass
    style.configure("G.Horizontal.TProgressbar", troughcolor="#e9e5dc", background=GREEN, bordercolor="#e9e5dc", lightcolor=GREEN, darkcolor=GREEN)
    bar = ttk.Progressbar(body, style="G.Horizontal.TProgressbar", maximum=len(STEPS) * 10, length=540)
    bar.pack(fill="x")
    status = tk.Label(body, text="", bg=BG, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=540)
    status.pack(fill="x", pady=(6, 0))

    detail_frame = tk.Frame(body, bg=BG)
    detail = tk.Text(detail_frame, height=7, font=("Consolas", 8), bg="#1e2629", fg="#d0d6d8", relief="flat", wrap="word")
    detail.pack(fill="both", expand=True)

    foot = tk.Frame(root, bg=BG, padx=28, pady=14)
    foot.pack(fill="x", side="bottom")

    def btn(parent, text, cmd, primary=False):
        return tk.Button(parent, text=text, command=cmd, font=(FONT, 10, "bold" if primary else "normal"), relief="flat", padx=18, pady=6,
                         bg=GREEN if primary else "white", fg="white" if primary else INK, activebackground="#185a50" if primary else "#eee",
                         activeforeground="white" if primary else INK, cursor="hand2", bd=0, highlightthickness=1, highlightbackground="#d8d2c6")

    q = queue.Queue()
    state = {"busy": False, "warn": False}
    log_file = None

    def log(msg, detail=False, warn=False):
        q.put(("log", msg, detail, warn))

    def set_step(key):
        q.put(("step", key))

    def toggle_detail():
        if detail_frame.winfo_ismapped():
            detail_frame.pack_forget()
            root.geometry(f"{w}x{h}")
        else:
            detail_frame.pack(fill="both", expand=True, pady=(8, 0))
            root.geometry(f"{w}x{h + 150}")

    def worker(kind):
        try:
            if kind == "install":
                install(log, set_step, desktop=desktop_var.get())
            else:
                uninstall(log)
            q.put(("done", kind, None))
        except Exception as e:  # noqa: BLE001
            log(traceback.format_exc(), detail=True)
            q.put(("done", kind, str(e)))

    def start(kind):
        nonlocal log_file
        if kind == "uninstall" and not messagebox.askyesno(APP_NAME, "確定要解除安裝嗎？\n（成績紀錄會保留，重新安裝後還看得到）"):
            return
        state["busy"] = True
        for b in foot.winfo_children():
            if isinstance(b, tk.Button) and b is not detail_btn:
                b.configure(state="disabled")
        HOME.mkdir(parents=True, exist_ok=True)
        try:
            log_file = open(LOG, "a", encoding="utf-8")
        except Exception:  # noqa: BLE001
            log_file = None
        threading.Thread(target=worker, args=(kind,), daemon=True).start()

    current = {"i": 0, "v": 0.0}

    def set_bar(v):
        current["v"] = v
        bar.configure(value=v)

    def poll():
        try:
            while True:
                item = q.get_nowait()
                if item[0] == "log":
                    _, msg, is_detail, warn = item
                    detail.insert("end", msg + "\n")
                    detail.see("end")
                    if log_file:
                        log_file.write(msg + "\n")
                    if warn:
                        state["warn"] = True
                    if not is_detail or msg.startswith(("Collecting", "Downloading", "Installing", "Successfully")):
                        status.configure(text=msg[:120])
                elif item[0] == "step":
                    keys = [k for k, _ in STEPS]
                    i = keys.index(item[1])
                    for k in keys[:i]:
                        step_labels[k].configure(text="✓", fg=GREEN)
                    step_labels[item[1]].configure(text="●", fg="#c47f00")
                    current["i"] = i
                    set_bar(i * 10 + 2)
                elif item[0] == "done":
                    _, kind, err = item
                    state["busy"] = False
                    if log_file:
                        log_file.close()
                    finish(kind, err)
        except queue.Empty:
            pass
        if state["busy"] and current["v"] < current["i"] * 10 + 9:
            set_bar(current["v"] + 0.05)
        root.after(100, poll)

    def finish(kind, err):
        for b in foot.winfo_children():
            b.destroy()
        if err:
            key = STEPS[current["i"]][0]
            step_labels[key].configure(text="✗", fg="#c2453b")
            status.configure(text="發生錯誤：" + err.splitlines()[0][:150], fg="#c2453b")
            if not detail_frame.winfo_ismapped():
                toggle_detail()
            btn(foot, "關閉", root.destroy).pack(side="right")
            btn(foot, "再試一次", lambda: (reset(), start("install")), True).pack(side="right", padx=8)
            messagebox.showerror(APP_NAME, f"安裝沒有完成：\n\n{err[:600]}\n\n詳細記錄：{LOG}")
            return
        if kind == "uninstall":
            status.configure(text="已解除安裝。", fg=GREEN)
            btn(foot, "關閉", root.destroy, True).pack(side="right")
            return
        for k, _ in STEPS:
            step_labels[k].configure(text="✓", fg=GREEN)
        set_bar(len(STEPS) * 10)
        status.configure(text=f"安裝完成！之後從桌面的「{APP_NAME}」捷徑開啟即可。", fg=GREEN)
        if state["warn"]:
            if messagebox.askyesno(APP_NAME, "這台電腦缺少 Microsoft Edge WebView2（軟體畫面需要它）。\n要現在開啟微軟的下載頁面嗎？"):
                webbrowser.open(WEBVIEW2_URL)
        btn(foot, "關閉", root.destroy).pack(side="right")
        btn(foot, f"開啟{APP_NAME}", lambda: (launch(), root.destroy()), True).pack(side="right", padx=8)
        if open_var.get():
            launch()
            root.after(1500, root.destroy)

    def reset():
        for k, _ in STEPS:
            step_labels[k].configure(text="○", fg=MUTED)
        status.configure(fg=MUTED)
        set_bar(0)
        for b in foot.winfo_children():
            b.destroy()
        build_buttons()

    def build_buttons():
        nonlocal detail_btn
        detail_btn = tk.Button(foot, text="顯示詳細記錄", command=toggle_detail, font=(FONT, 9), relief="flat", bg=BG, fg=MUTED, bd=0, cursor="hand2", activebackground=BG)
        detail_btn.pack(side="left")
        btn(foot, "更新" if old else "開始安裝", lambda: start("install"), True).pack(side="right")
        if old:
            btn(foot, "解除安裝", lambda: start("uninstall")).pack(side="right", padx=8)

    detail_btn = None
    build_buttons()
    if error:
        status.configure(text="自動更新沒有完成：" + error.splitlines()[0][:150] + "　請按「更新」再試一次。", fg="#c2453b")
    root.protocol("WM_DELETE_WINDOW", lambda: (not state["busy"] or messagebox.askyesno(APP_NAME, "安裝還沒完成，確定要關閉嗎？")) and root.destroy())
    root.after(100, poll)
    root.mainloop()


# ---------- 文字模式（沒有 tkinter 時） ----------
def console(uninstall_mode=False):
    print(f"==== {APP_NAME} v{VERSION} 安裝程式 ====")
    print(f"安裝位置：{HOME}\n")
    names = dict(STEPS)

    def log(msg, detail=False, warn=False):
        if not detail or msg.startswith(("Collecting", "Successfully", "ERROR")):
            print(("  ⚠ " if warn else "  ") + msg)

    try:
        if uninstall_mode:
            uninstall(log)
        else:
            install(log, lambda k: print(f"\n▶ {names[k]}"))
            print(f"\n✓ 安裝完成！之後從桌面的「{APP_NAME}」捷徑開啟即可。")
            if not has_webview2():
                print(f"⚠ 這台電腦缺少 Microsoft Edge WebView2，請到 {WEBVIEW2_URL} 安裝。")
            launch()
    except Exception as e:  # noqa: BLE001
        print(f"\n✗ 安裝沒有完成：\n{e}")
        return 1
    return 0


if __name__ == "__main__":
    if "--console" in sys.argv or "--uninstall" in sys.argv:
        sys.exit(console("--uninstall" in sys.argv))
    err = None
    # 已經安裝過 → 直接更新，不跳出安裝視窗（加 --gui 才顯示，例如要解除安裝時）
    if installed_version() and "--gui" not in sys.argv:
        err = auto_update()
        if err is None:
            sys.exit(0)
    try:
        gui(err)
    except ImportError:
        sys.exit(console())
