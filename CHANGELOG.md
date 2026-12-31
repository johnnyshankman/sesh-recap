# Changelog

## Unreleased

- Experimental: `sesh-recap transcribe --one-mic` labels two speakers in a recording made with one mic, such as a phone voice memo.

## 0.10.0

- Renamed from dictate to sesh-recap. The command, settings folder (`~/.config/sesh-recap`) and default save folder (`~/Documents/sesh-recap`) changed to match.

## 0.9.0

First version prepared for other people to use.

- One purpose: record, transcribe and summarize therapy sessions. `sesh-recap record` does all three.
- New commands replace the old flags: `record`, `last`, `transcribe`, `summarize`, `setup`, `doctor`.
- Setup wizard, `sesh-recap doctor`, man page, `--version`, uninstaller and tests.
- Settings moved to `~/.config/sesh-recap/config.toml`, so updates never touch them.
- Removed mic dictation and transcribing other audio files.
