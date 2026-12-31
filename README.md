# sesh-recap

[![Test](https://github.com/johnnyshankman/sesh-recap/actions/workflows/test.yml/badge.svg)](https://github.com/johnnyshankman/sesh-recap/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![macOS 14+, Apple silicon](https://img.shields.io/badge/macOS_14+-Apple_silicon-lightgrey.svg)

**Record, transcribe and summarize your therapy sessions, entirely on your Mac.**

Join a video call, run one command, and get a transcript of who said what plus a summary to look back on.

**Your sessions stay private.** Everything is made and saved on your Mac, and nothing is ever uploaded. No account, cloud or tracking. It works offline once the models are downloaded.

```console
$ sesh-recap record
Press Enter twice to stop.
● 12:34   Me ✓   Therapist ✓
```

## Install

Needs Apple silicon (M1 or newer), macOS 14 or newer, and [Homebrew](https://brew.sh).

1. **Optional, for summaries:** install [LM Studio](https://lmstudio.ai/download) and open it once. Download your favorite text-to-summary model, or let setup get one for you.
2. Install `sesh-recap` (about 3 GB with the transcription model):

   ```bash
   xcode-select --install
   brew install ffmpeg python@3.13
   git clone https://github.com/johnnyshankman/sesh-recap.git
   cd sesh-recap
   ./install.sh
   ```

3. Answer the setup questions. Allow **Microphone** and **Screen Recording** for your terminal, then reopen it. Screen Recording is how macOS lets it hear the call. No video is kept.

## Use

1. **Get your therapist's OK to record.** Some places require it by law.
2. Put on headphones if you can, and keep the Mac open and plugged in.
3. Run `sesh-recap record`, and check that both names show `✓` once you've each spoken.
4. **Press Enter twice** to stop. The transcript and summary follow in a few minutes.

| Command | What it does |
|---|---|
| `sesh-recap record` | Record, transcribe and summarize a session |
| `sesh-recap last` | Open the newest summary |
| `sesh-recap transcribe [FILE]` | Redo a transcript (default: newest) |
| `sesh-recap summarize [FILE]` | Redo a summary (default: newest) |
| `sesh-recap setup` | Change models and settings |
| `sesh-recap doctor --test` | Check everything, including your mic |

Sessions are saved in `~/Documents/sesh-recap` as a recording (`.m4a`), transcript (`.txt`) and summary (`.summary.md`). **They aren't encrypted, so turn on FileVault.** Backups and iCloud will copy them if they cover that folder.

## Models

Setup suggests models for your Mac's memory, downloads them, and lists any already in LM Studio.

**Recommended, if your Mac can handle them:** [`mlx-community/whisper-large-v3-turbo`](https://huggingface.co/mlx-community/whisper-large-v3-turbo) and [`gemma-4-26b-a4b-it`](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-8bit). Otherwise, experiment and use whatever runs comfortably:

| Memory | Transcription | Summaries (download size) |
|---|---|---|
| 8 GB | [`whisper-small-mlx`](https://huggingface.co/mlx-community/whisper-small-mlx) | [`google/gemma-4-e2b`](https://lmstudio.ai/models/google/gemma-4-e2b) (4 GB), or none |
| 16-24 GB | `whisper-large-v3-turbo` | [`google/gemma-4-12b`](https://lmstudio.ai/models/google/gemma-4-12b) (7 GB) |
| 32-36 GB | `whisper-large-v3-turbo` | [`google/gemma-4-26b-a4b`](https://lmstudio.ai/models/google/gemma-4-26b-a4b), 4-bit (16 GB) |
| 48 GB+ | `whisper-large-v3-turbo` | [`gemma-4-26b-a4b-it`](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-8bit), 8-bit (28 GB) |

Only the 48 GB+ row is well tested. The smaller Gemma models are suggested by size.

<details>
<summary><b>Advanced: use other models</b></summary>

**Summaries:** download any chat model in LM Studio (`⌘2` to search), then pick it in setup. To download from Hugging Face yourself, put it in LM Studio's folder as `publisher/model`:

```bash
brew install hf
hf download mlx-community/gemma-4-26b-a4b-it-8bit \
  --local-dir ~/.lmstudio/models/mlx-community/gemma-4-26b-a4b-it-8bit
```

**Transcription:** choose "Another model" in setup and enter the Hugging Face name or folder of a [Whisper model in MLX format](https://huggingface.co/collections/mlx-community/whisper). LM Studio can't run Whisper models, so ignore any error it shows for one. `sesh-recap` runs them itself.

</details>

## Limits

- **Transcripts have mistakes.** Check the recording before relying on a quote.
- **Summaries can miss important things.** They're a memory aid, not medical advice or a clinical record.
- **Without headphones,** small words can go missing when you both talk at once.
- **Two speakers, on a call.** Extra people on the call share one name, and in-person sessions aren't supported.
- **Tested only in English,** on an M1 Max with macOS 14. There, 45 minutes takes about 5 minutes to transcribe and 1 to summarize.

## Troubleshooting

Start with `sesh-recap doctor --test`, which tells you how to fix what it finds.

- **A step failed:** your recording is safe. Run `sesh-recap transcribe` or `sesh-recap summarize` again.
- **Slow, or summaries fail:** pick a smaller summary model in setup.
- **Your therapist's words are under your name:** use headphones or lower the volume.

## More

- **Settings**, including speaker names and your own summary prompt (start from `prompt.txt`): `~/.config/sesh-recap/config.toml`
- **Manual:** `man sesh-recap`
- **Update:** `git pull && ./install.sh`
- **Remove:** `./uninstall.sh` (keeps your sessions)
- **How it works:** a small Swift recorder keeps your mic and the call on separate channels, [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) transcribes each one, and LM Studio runs the summary model.

[MIT license](LICENSE)
