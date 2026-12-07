r"""Checks everything the yt-clip skill needs, and installs what's missing with --install.

  python check_setup.py            report only
  python check_setup.py --install  install missing tools (winget on Windows, Homebrew on Mac)

whisper.cpp (whisper-cli) is always installed: it gives the accurate word times that captions and
swear beeps need. Windows: the official release zip from github.com/ggml-org/whisper.cpp, checked
against GitHub's sha256, unpacked to %LOCALAPPDATA%\whisper-cpp. Mac: brew install whisper-cpp.

Python itself is handled by the python-setup skill (this script needs Python to run).
Everything is installed system-wide for the user, so other skills can use the same tools.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

from _common import IS_MAC, IS_WIN, data_dir, which

# tool -> (winget id, brew formula)
TOOLS = {
    "ffmpeg": ("Gyan.FFmpeg", "ffmpeg"),
    "ffprobe": ("Gyan.FFmpeg", "ffmpeg"),
    "yt-dlp": ("yt-dlp.yt-dlp", "yt-dlp"),
    "deno": ("DenoLand.Deno", "deno"),
}
MODELS = ("ggml-base.bin", "ggml-large-v3-turbo-q5_0.bin")
FILMCRAFT = (r"C:\Program Files\ArtCraft\FilmCraft\filmcraft-cli.exe" if IS_WIN
             else "/Applications/FilmCraft.app/Contents/MacOS/filmcraft-cli")


def ffmpeg_has_whisper():
    ff = which("ffmpeg")
    if not ff:
        return False
    out = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return any(line.split()[1:2] == ["whisper"] for line in out.splitlines() if line.strip())


def whisper_cli():
    if IS_WIN:
        p = os.path.join(os.environ.get("LOCALAPPDATA", ""), "whisper-cpp", "whisper-cli.exe")
        if os.path.exists(p):
            return p
    return which("whisper-cli")


def install_whisper_cpp_windows():
    r"""Latest whisper-bin-x64.zip from the official GitHub release, sha256-checked, to %LOCALAPPDATA%\whisper-cpp."""
    print("installing whisper.cpp ...", flush=True)
    req = urllib.request.Request("https://api.github.com/repos/ggml-org/whisper.cpp/releases/latest",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "stream-clip-setup"})
    rel = json.load(urllib.request.urlopen(req, timeout=30))
    asset = next((a for a in rel.get("assets", []) if a["name"] == "whisper-bin-x64.zip"), None)
    if not asset:
        sys.exit(f"whisper.cpp {rel.get('tag_name')}: no whisper-bin-x64.zip in the release.")
    tmp = tempfile.mkdtemp()
    try:
        z = os.path.join(tmp, "whisper-bin-x64.zip")
        urllib.request.urlretrieve(asset["browser_download_url"], z)
        want = (asset.get("digest") or "").removeprefix("sha256:")
        got = hashlib.sha256(open(z, "rb").read()).hexdigest()
        if want and got != want:
            sys.exit("whisper.cpp download failed its checksum: not installed.")
        dest = os.path.join(os.environ["LOCALAPPDATA"], "whisper-cpp")
        os.makedirs(dest, exist_ok=True)
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                b = os.path.basename(n)
                if b == "whisper-cli.exe" or (b.endswith(".dll") and (b.startswith("ggml") or b == "whisper.dll")):
                    with zf.open(n) as src, open(os.path.join(dest, b), "wb") as out:
                        shutil.copyfileobj(src, out)
        print(f"whisper.cpp {rel.get('tag_name')} -> {dest}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def install(pkgs):
    if "whisper-cpp" in pkgs and IS_WIN:
        install_whisper_cpp_windows()
        pkgs = [p for p in pkgs if p != "whisper-cpp"]
    if not pkgs:
        return
    if IS_WIN:
        for p in dict.fromkeys(pkgs):
            print(f"installing {p} ...", flush=True)
            subprocess.run(["winget", "install", "--id", p, "-e", "--accept-source-agreements",
                            "--accept-package-agreements", "--silent"])
    elif IS_MAC:
        brew = which("brew")
        if not brew:
            sys.exit("Homebrew is missing: follow the python-setup skill (it installs Homebrew) first.")
        subprocess.run([brew, "install", *dict.fromkeys(pkgs)])
    else:
        sys.exit("Linux: install these with your package manager: " + " ".join(pkgs))


def report():
    rows, missing = [], []
    rows.append(("python", sys.version.split()[0], sys.version_info >= (3, 9)))
    for t, (wg, br) in TOOLS.items():
        p = which(t)
        rows.append((t, p or "MISSING", bool(p)))
        if not p:
            missing.append(wg if IS_WIN else br)
    cli = whisper_cli()
    rows.append(("whisper.cpp", cli or "MISSING (accurate word times for captions and beeps)", bool(cli)))
    if not cli:
        missing.append("whisper-cpp")
    rows.append(("ffmpeg whisper", "yes" if ffmpeg_has_whisper() else "no (fine: whisper.cpp is used)", True))
    mdir = data_dir("whisper-models")
    have = [m for m in MODELS if os.path.exists(os.path.join(mdir, m))]
    rows.append(("whisper models", ", ".join(have) if have else "none yet (downloaded automatically when first needed)", True))
    fc = os.path.exists(FILMCRAFT)
    rows.append(("FilmCraft", "installed" if fc else "not installed (optional)", True))
    for name, val, ok in rows:
        print(f"{'OK ' if ok else '-- '} {name:15} {val}")
    return missing


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--install", action="store_true")
    a = ap.parse_args()
    missing = report()
    if missing and a.install:
        install(missing)
        print("\nafter install:")
        missing = report()
    print("\nREADY" if not missing else "\nMISSING: " + ", ".join(dict.fromkeys(missing)) +
          ("" if a.install else "   (run with --install)"))
