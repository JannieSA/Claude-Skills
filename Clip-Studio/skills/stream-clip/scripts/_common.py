"""Shared helpers for the yt-clip scripts (Python 3.9+, standard library only, Mac + Windows)."""
import os
import shutil
import subprocess
import sys

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"


def refresh_path():
    """Pick up tools installed after this shell started (winget/brew update PATH for new shells only)."""
    extra = []
    if IS_WIN:
        import winreg
        for root, key in ((winreg.HKEY_CURRENT_USER, r"Environment"),
                          (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            try:
                with winreg.OpenKey(root, key) as k:
                    extra += os.path.expandvars(winreg.QueryValueEx(k, "Path")[0]).split(";")
            except OSError:
                pass
    else:
        extra += ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin")]
    cur = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(dict.fromkeys([p for p in cur + extra if p]))


def which(name):
    refresh_path()
    return shutil.which(name)


def data_dir(name):
    """Per-user app data folder shared by every skill: %LOCALAPPDATA%\\<name> or ~/Library/Application Support/<name>."""
    if IS_WIN:
        base = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
    elif IS_MAC:
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share"))
    return os.path.join(base, name)


def parse_time(v):
    """'1:02:03.5', '02:03' or '123.5' -> seconds."""
    v = str(v).strip()
    secs = 0.0
    for part in v.split(":"):
        secs = secs * 60 + float(part)
    return secs


def hms(s):
    s = int(max(0, s))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def utf8_stdout():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
