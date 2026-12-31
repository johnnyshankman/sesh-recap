# Changelog

## 0.11.0

- `sesh-recap setup` now suggests a summary model for your Mac's memory and downloads it through LM Studio.
- Setup lists Whisper models already in LM Studio, and accepts any other by Hugging Face name or folder.

## 0.10.0

- Renamed from dictate to sesh-recap. The command, settings folder (`~/.config/sesh-recap`) and default save folder (`~/Documents/sesh-recap`) changed to match.

## 0.9.0

First version prepared for other people to use.

- One purpose: record, transcribe and summarize therapy sessions. `sesh-recap record` does all three.
- New commands replace the old flags: `record`, `last`, `transcribe`, `summarize`, `setup`, `doctor`.
- Setup wizard, `sesh-recap doctor`, man page, `--version`, uninstaller and tests.
- Settings moved to `~/.config/sesh-recap/config.toml`, so updates never touch them.
- Removed mic dictation and transcribing other audio files.
