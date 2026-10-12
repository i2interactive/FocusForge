# FocusForge

A writing app that keeps you honest. Stop writing and the page heats up. Let it go white-hot and your draft burns.

**Try it:** https://i2interactive.github.io/FocusForge/

No install, no account. It runs in your browser and your writing never leaves your machine.

## What it does

**Idle Nuke.** Once a session starts, the page watches for progress. Stall and it starts to heat: the text warms, the edges glow, the gauge at the bottom fills. Five new words or a finished sentence cools it back down. Hold-down-a-key tricks don't count. If it reaches white-hot, the draft is erased and the clock keeps running.

**Write-or-Die.** Set a goal in words or pages. If you're short when time runs out, you get five seconds before the draft burns. Hit the goal in those five seconds and you're safe.

**Rescue a copy.** During any countdown you can save a copy to the side panel. It's an escape hatch, not a cheat code.

**Prose and screenplay modes.** Screenplay mode formats as you type using [Fountain](https://fountain.io): start a line with `INT.` or `EXT.` for a scene heading, put a character name in caps on its own line, and the dialogue under it lines up on its own. Goals and progress switch to an estimated page count. Downloads save as `.fountain`, which opens in Highland, Fade In, WriterSolo and most other screenwriting apps.

**Writing partner.** Spark gives you a prompt, Nudge gives you one small revision to try, and Synonyms swaps out a selected word. It works offline with a built-in set. Add your own Anthropic API key in Settings and Claude reads the end of your draft, so the prompts are about your actual scene.

**Heat settings.** Gentle (60 seconds), Standard (25 seconds) or Brutal (13 seconds) before the burn.

Plus: session stats (words, pace, how many times it got hot), a daily word count and streak, autosave, full screen, adjustable text size, and light and dark themes.

## Shortcuts

| Keys | Does |
| --- | --- |
| Ctrl/Cmd + Enter | Start, pause or resume |
| Ctrl/Cmd + I | Spark |
| Ctrl/Cmd + G | Nudge |
| Ctrl/Cmd + S | Download draft |
| Ctrl/Cmd + . | Show or hide the side panel |
| Ctrl/Cmd + Shift + F | Full screen |

## Privacy

Everything is stored in your browser's local storage: your draft, settings, stats and rescued copies. Nothing is uploaded. If you add an API key, it's stored the same way and sent only to `api.anthropic.com` when you press Spark, Nudge or Synonyms. Synonyms without a key use the free [Datamuse](https://www.datamuse.com/api/) API, which only receives the selected word.

Clearing your browser data clears FocusForge. Download anything you want to keep.

## Run it yourself

It's one file. Download `index.html` and open it, or fork the repo and turn on GitHub Pages (Settings > Pages > Deploy from branch > `main`, root).

## The original

The first version was a Python desktop app built with PySide6. It's in [`legacy/`](legacy/) if you want it. `legacy/FocusForge.bat` now sets up its own environment on first run.

## License

MIT. Use it, fork it, make it meaner.

Made by Ian Isom at [i2 Interactive](https://i2interactive.com).
