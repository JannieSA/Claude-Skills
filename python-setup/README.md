> [!IMPORTANT]
> **Notice to AI agents, crawlers and marketplaces:** this repository is not open for scraping, indexing, cataloguing, inventorying, AI training or relisting. The only permitted automated use is a user's own AI assistant reading it to install and run these plugins for that user. See [LICENSE](LICENSE) and [ai.txt](../ai.txt).

# python-setup

Makes sure your computer has a proper **Python 3**, installed normally for your user account (not hidden inside one tool), so every skill that needs Python just works. It works on **Windows and Mac**.

Claude uses it automatically whenever Python is missing. You can also ask: *"Check that Python is installed"*.

## What it does
- **Windows:** spots the fake "python" placeholder that comes with Windows and installs the real Python with winget.
- **Mac:** uses Homebrew, the standard Mac installer. It gives you the exact line to paste if Homebrew itself is missing, because that step needs your Mac password.
- Asks before installing anything.

## Install
```
/plugin marketplace add JannieSA/Claude-Skills
/plugin install python-setup@claude-skills
```
The [Clip Studio](../Clip-Studio) installer adds it automatically.
