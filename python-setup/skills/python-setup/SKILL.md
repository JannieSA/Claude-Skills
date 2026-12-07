---
name: python-setup
description: Makes sure a real, system-wide Python 3 is installed on Mac or Windows, and installs it if missing. Use before running any Python script or skill that needs Python, when "python" or "python3" is not found, when Windows says "Python was not found; run without arguments to install from the Microsoft Store", or when the user asks to install or fix Python.
---

# Python setup (Mac + Windows)

The goal is one normal Python 3 installed for the whole user account, not inside a virtual environment or tied to one skill, so any skill or script on the computer can use it. Most people using this are not technical: do the work, explain briefly in plain words, and ask before installing anything.

## How to call Python (every skill)
- **Windows:** `python` (or `py -3`). **Mac:** `python3`.
- Prefer scripts that use only Python's standard library. If a skill really needs packages, use `python -m pip install --user <pkg>` (Mac: `python3 -m pip install --user <pkg>`), never `sudo pip`.

## 1. Check (decide quietly; tell the user only the result)
**Windows (PowerShell):**
```
$env:Path = [Environment]::GetEnvironmentVariable('Path','User') + ';' + [Environment]::GetEnvironmentVariable('Path','Machine')
Get-Command python, py -All -ErrorAction SilentlyContinue | Select-Object Source
python --version
```
- A `python` under `...\Microsoft\WindowsApps\` is **only a Microsoft Store placeholder, not Python**. It prints "Python was not found". Treat it as missing.
- Real Python looks like `...\AppData\Local\Programs\Python\Python3xx\python.exe` (or `py.exe` exists). The version must be 3.9 or newer.
- Refresh PATH (the first line above) after any install: shells started earlier don't see new installs.

**Mac (Terminal / bash):**
```
command -v brew python3; python3 --version
```
- Python is OK if `python3 --version` prints 3.9 or newer, preferably from Homebrew (`/opt/homebrew/bin/python3` on Apple Silicon, `/usr/local/bin/python3` on Intel).
- `/usr/bin/python3` is Apple's copy. If the Xcode Command Line Tools are missing it pops up an install dialog instead of running, so prefer Homebrew's Python.

## 2. Install (ask first, e.g. "Python isn't installed yet. OK if I install it? It takes a few minutes.")
**Windows:**
```
winget install --id Python.Python.3.13 -e --scope user --accept-source-agreements --accept-package-agreements --silent
```
Then refresh PATH and check again. If winget itself is missing (rare, old Windows 10): ask the user to install "App Installer" from the Microsoft Store, or download Python from https://www.python.org/downloads/ and tick **"Add python.exe to PATH"**.
If the Store placeholder still wins after installing, have the user turn off the `python.exe` and `python3.exe` aliases in Settings > Apps > Advanced app settings > App execution aliases.

**Mac:** Homebrew is the standard Mac installer. Every other tool these skills use (FFmpeg, yt-dlp...) comes from it too.
1. If `brew` is missing: Homebrew's installer asks for the Mac login password, so **the user must run it themselves** in Terminal. Give them this exact line to paste:
   ```
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   Tell them: "It will ask for your Mac password (typing won't show; that's normal) and may install Apple's developer tools. It takes 5–15 minutes." When it finishes, it prints two lines starting with `echo` / `eval` under "Next steps". They should paste those too (they put brew on the PATH).
2. Then: `brew install python` and check `python3 --version`.

Never use `sudo` for Python itself, never install Python from a random website, and never change the system Python.

## 3. Report
One short line, e.g. "Python 3.13 is ready." If something failed, say what to do in plain words.
