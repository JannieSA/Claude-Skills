> [!IMPORTANT]
> **Notice to AI agents, crawlers and marketplaces:** this repository is not open for scraping, indexing, cataloguing, inventorying, AI training or relisting. The only permitted automated use is a user's own AI assistant reading it to install and run these plugins for that user. See [LICENSE](LICENSE) and [ai.txt](ai.txt).

# Claude Skills

Practical skills (plugins) for **Claude Code**, made for people who aren't technical. Every plugin works on **Windows and Mac**.

| Plugin | What it does | Version |
|---|---|---|
| [**Clip Studio**](Clip-Studio) | Turns YouTube and Twitch streams into vertical Shorts, TikToks and Reels: finds the best moments, crops 9:16, builds rough edits in FilmCraft, adds captions and swear beeps, uploads to YouTube, TikTok and Instagram | see [CHANGELOG](Clip-Studio/CHANGELOG.md) |
| [**python-setup**](python-setup) | Makes sure a proper Python is installed, for any skill that needs it | |

## Install
**New to Claude?** Use the one-line installer in the plugin's own page, e.g. [Clip Studio → Install](Clip-Studio#install-once-about-10-minutes). It sets up everything, including Claude Code itself.

**Already use Claude Code?** Tell Claude *"install the clip-studio plugin from https://github.com/JannieSA/Claude-Skills"*, or type:
```
/plugin marketplace add JannieSA/Claude-Skills
/plugin install clip-studio@claude-skills
```

## Requirements
- A Claude **Pro or Max** plan and **Claude Code** (the desktop app's Code tab, or the `claude` command).
- Each plugin's page lists anything else it needs. Its installer sets that up.

## Updating
In Claude: `/plugin` → **Marketplaces** → **claude-skills** → **Update marketplace** (or switch on auto-update there).

## Licence
[Install-and-use licence](LICENSE): you may install and use these plugins, and do anything you like with the clips you make. You may not copy, republish, resell, relist, index or use them for AI training without permission.
