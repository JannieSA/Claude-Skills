#!/bin/bash
# Clip Studio installer for Mac. Safe to run again: it skips what is already there.
# Run in Terminal:
#   curl -fsSL https://raw.githubusercontent.com/JannieSA/Claude-Skills/main/Clip-Studio/install/install-mac.sh | bash
# Installs for the current user, system-wide, so other skills can use the same tools:
#   Homebrew, Python, FFmpeg, yt-dlp, Deno, whisper.cpp, Claude Code, and the clip-studio + python-setup plugins.
main() {
  step() { printf "\n\033[1;36m== %s ==\033[0m\n" "$1"; }
  load_brew() { for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$("$b" shellenv)" && return 0; done; return 1; }
  export PATH="$HOME/.local/bin:$PATH"

  printf "\033[1;32mClip Studio setup: this takes about 5-20 minutes.\033[0m\n"

  step "Homebrew (the standard Mac installer)"
  command -v brew >/dev/null || load_brew
  if ! command -v brew >/dev/null; then
    echo "Homebrew will now install. It asks for your Mac login password: typing won't show, that's normal."
    echo "It may also install Apple's developer tools (a popup). This can take 5-15 minutes."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" </dev/tty
    load_brew || { echo "Homebrew didn't install. Run this installer again, or see https://brew.sh"; return 1; }
    grep -q 'brew shellenv' "$HOME/.zprofile" 2>/dev/null || echo "eval \"\$($(command -v brew) shellenv)\"" >> "$HOME/.zprofile"
  fi
  echo "OK"

  step "Python and video tools"
  brew install python ffmpeg yt-dlp deno   # already-installed ones are skipped
  step "Speech-to-text (whisper.cpp, for accurate caption and beep timing)"
  brew install whisper-cpp || echo "whisper-cpp did not install: run this again, or ask Claude to check the stream-clip setup."

  step "Claude Code"
  if command -v claude >/dev/null; then echo "Already installed"; else curl -fsSL https://claude.ai/install.sh | bash; fi
  export PATH="$HOME/.local/bin:$PATH"

  step "Skills (Claude plugins)"
  if command -v claude >/dev/null; then
    claude plugin marketplace add JannieSA/Claude-Skills
    claude plugin install python-setup@claude-skills --scope user
    claude plugin install clip-studio@claude-skills --scope user
  else
    echo "Claude Code isn't ready yet. Open a new Terminal window and run this installer again."; return 1
  fi

  step "Your clips folder"
  CLIPS="$HOME/Documents/Stream-Clips"; mkdir -p "$CLIPS/videos"; echo "$CLIPS"

  step "Check"
  for t in python3 ffmpeg yt-dlp deno claude; do
    if command -v "$t" >/dev/null; then printf "%-8s OK\n" "$t"; else printf "%-8s MISSING - run this installer again\n" "$t"; fi
  done

  printf "\n\033[1;32mAll set!\033[0m\n"
  echo "1. Open the Claude desktop app (https://claude.ai/download), sign in, go to the Code tab and choose this folder:"
  echo "   $CLIPS"
  echo "   (or in Terminal:  cd \"$CLIPS\" && claude )"
  echo "2. Ask: 'Give me 3 clip ideas from <YouTube or Twitch link>'"
  echo "Optional: if you use the FilmCraft editor, ask Claude to 'connect FilmCraft'."
}
main "$@"
