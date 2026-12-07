# Changelog

## 1.0.0
- First release: checks for a proper, system-wide Python 3 on Windows and Mac, and installs it if missing.
- Windows: spots the Microsoft Store "python" placeholder and installs real Python with winget.
- Mac: installs Python with Homebrew, guiding the user through the one step that needs their password.
