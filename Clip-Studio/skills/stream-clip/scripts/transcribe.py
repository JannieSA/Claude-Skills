"""Speech-to-text with whisper (whisper.cpp ggml models). Only needed when a video has NO captions.

  python transcribe.py --estimate audio.m4a             which model this computer will use + rough minutes
  python transcribe.py audio.m4a out.srt                transcribe (model picked automatically)
  python transcribe.py audio.m4a out.srt --model turbo  force the accurate model (e.g. for a short clip section)
  python transcribe.py --download [auto|base|turbo|all] fetch models ahead of time (auto = what this computer needs)

Automatic model rule:
  * graphics card (NVIDIA) or Apple chip  -> turbo for everything (fast there, and accurate)
  * ordinary computer                     -> base for the full video (good enough to find context);
                                             then turbo on just the 1-2 min sections being clipped
Models live in a shared per-user folder (any skill can use them), and download on first use:
  Windows: %LOCALAPPDATA%\\whisper-models     Mac: ~/Library/Application Support/whisper-models
Engine: FFmpeg's built-in whisper filter if this FFmpeg has it (Windows),
otherwise whisper.cpp's `whisper-cli` (Mac: brew install whisper-cpp).
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request

from _common import IS_MAC, data_dir, which

MODELS = {"base": "ggml-base.bin", "turbo": "ggml-large-v3-turbo-q5_0.bin"}
SIZE_MB = {"base": 141, "turbo": 547}
BASE_URL = "https://huggingface.co/ggerganov/whisper.cpp/resolve/main/"
MODEL_DIR = data_dir("whisper-models")
# rough seconds of processing per minute of audio (measured: RTX 4080 turbo 6.5 s; others estimated)
SPEED = {("fast", "turbo"): 7, ("fast", "base"): 9, ("slow", "base"): 10, ("slow", "turbo"): 45}


def hardware():
    if IS_MAC and platform.machine() == "arm64":
        return "fast", "Apple chip"
    if which("nvidia-smi"):
        return "fast", "NVIDIA graphics card"
    return "slow", "no graphics card"


def auto_model():
    return "turbo" if hardware()[0] == "fast" else "base"


def download(choice):
    keys = list(MODELS) if choice == "all" else [auto_model() if choice == "auto" else choice]
    os.makedirs(MODEL_DIR, exist_ok=True)
    for key in keys:
        dst = os.path.join(MODEL_DIR, MODELS[key])
        if os.path.exists(dst) and os.path.getsize(dst) > 100_000_000:
            print(f"{MODELS[key]} already there")
            continue
        print(f"downloading {MODELS[key]} ({SIZE_MB[key]} MB) ...", flush=True)
        tmp = dst + ".part"
        urllib.request.urlretrieve(BASE_URL + MODELS[key], tmp)
        os.replace(tmp, dst)
    print(f"models in {MODEL_DIR}")


def duration_min(path):
    out = subprocess.run([which("ffprobe"), "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout
    return float(out.strip() or 0) / 60


def estimate(path):
    tier, what = hardware()
    model = auto_model()
    mins = duration_min(path)
    est = mins * SPEED[(tier, model)] / 60
    print(f"computer: {what} -> model: {model}")
    print(f"audio: {mins:.0f} min -> roughly {max(1, round(est))} min to transcribe")
    if tier == "slow":
        print("tip: for exact cut points, re-run just the chosen 1-2 min section with --model turbo")


def ffmpeg_has_whisper():
    ff = which("ffmpeg")
    if not ff:
        return False
    out = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    return any(line.split()[1:2] == ["whisper"] for line in out.splitlines() if line.strip())


def transcribe(src, out, model, lang="en"):
    model = auto_model() if model == "auto" else model
    mfile = MODELS[model]
    if not os.path.exists(os.path.join(MODEL_DIR, mfile)):
        download(model)
    src, out = os.path.abspath(src), os.path.abspath(out)
    print(f"transcribing with {model} ...", flush=True)
    if ffmpeg_has_whisper():
        # Filter options can't take Windows paths (':' clashes), so run inside the model folder
        # with plain file names and move the result afterwards.
        tmp_name = "_transcribe_out.srt"
        af = (f"aresample=16000,aformat=channel_layouts=mono,"
              f"whisper=model={mfile}:language={lang}:queue=20:destination={tmp_name}:format=srt")
        subprocess.run([which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", src, "-vn",
                        "-af", af, "-f", "null", "-"], cwd=MODEL_DIR, check=True)
        shutil.move(os.path.join(MODEL_DIR, tmp_name), out)
    elif which("whisper-cli"):
        with tempfile.TemporaryDirectory() as td:
            wav = os.path.join(td, "a.wav")
            subprocess.run([which("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", src,
                            "-ar", "16000", "-ac", "1", wav], check=True)
            base = os.path.join(td, "out")
            subprocess.run([which("whisper-cli"), "-m", os.path.join(MODEL_DIR, mfile), "-f", wav,
                            "-l", lang, "-osrt", "-of", base], check=True)
            shutil.move(base + ".srt", out)
    else:
        sys.exit("no whisper engine: run  python check_setup.py --install")
    print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--model", choices=["auto", *MODELS], default="auto")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--estimate", metavar="AUDIO")
    ap.add_argument("--download", nargs="?", const="auto", choices=["auto", "all", *MODELS])
    a = ap.parse_args()
    if a.download:
        download(a.download)
    elif a.estimate:
        estimate(a.estimate)
    elif a.src and a.out:
        transcribe(a.src, a.out, a.model, a.lang)
    else:
        ap.error("give SRC OUT, or --estimate AUDIO, or --download")
