# Changelog

## Unreleased

- Experimental: `dictate transcribe --one-mic` labels two speakers in a recording made with one mic, such as a phone voice memo.

## 0.9.0

First version prepared for other people to use.

- One purpose: record, transcribe and summarize therapy sessions. `dictate record` does all three.
- New commands replace the old flags: `record`, `last`, `transcribe`, `summarize`, `setup`, `doctor`.
- Setup wizard, `dictate doctor`, man page, `--version`, uninstaller and tests.
- Settings moved to `~/.config/dictate/config.toml`, so updates never touch them.
- Removed mic dictation and transcribing other audio files.
