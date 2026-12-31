# sesh-recap

[![Test](https://github.com/johnnyshankman/sesh-recap/actions/workflows/test.yml/badge.svg)](https://github.com/johnnyshankman/sesh-recap/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![macOS 14+, Apple silicon](https://img.shields.io/badge/macOS_14+-Apple_silicon-lightgrey.svg)

**Record, transcribe and summarize your therapy sessions, entirely on your Mac.**

`sesh-recap` records a session you have over video call, writes down who said what, and gives you a summary to look back on.

**Your sessions stay private.** Recordings, transcripts and summaries are made and saved on your Mac, and `sesh-recap` never uploads them. There's no account, cloud or tracking. Once the models are downloaded, it works offline, and the code is open for anyone to check.

```console
$ sesh-recap record
Press Enter twice to stop.
● 12:34   Me ✓   Therapist ✓
```

[Install](#install) · [Models](#models) · [Use](#use) · [Your files](#your-files) · [What to expect](#what-to-expect) · [Settings](#settings) · [Troubleshooting](#troubleshooting)

## Install

You need a Mac with Apple silicon (M1 or newer), macOS 14 or newer, and [Homebrew](https://brew.sh).

**1. Optional: install [LM Studio](https://lmstudio.ai/download)** and open it once. It's only needed for summaries. Without it, you still get recordings and transcripts, and you can add it later. Setup can download a model for you, or you can download your favorite text-to-summary model yourself. See [Models](#models) for suggestions.

**2. Install `sesh-recap`:**

```bash
xcode-select --install
brew install ffmpeg python@3.13
git clone https://github.com/johnnyshankman/sesh-recap.git
cd sesh-recap
./install.sh
```

**3. Answer the setup questions.** Setup starts by itself, asks for a save folder and models, downloads them, then tests your mic. Without the summary model, everything is about a 3 GB download.

macOS will ask for two permissions for your terminal app: **Microphone**, and **Screen Recording**, which is how macOS lets it hear the call. No video is kept. Quit and reopen the terminal after allowing them.

## Models

`sesh-recap` uses two models: one to transcribe, and an optional one to summarize, which runs in LM Studio.

**Recommended, if your Mac can handle them:**

- Transcription: [`mlx-community/whisper-large-v3-turbo`](https://huggingface.co/mlx-community/whisper-large-v3-turbo)
- Summaries: [`gemma-4-26b-a4b-it`](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-8bit) (8-bit)

Otherwise, experiment and use whatever runs comfortably. Starting points by memory (Apple menu > About This Mac):

| Memory | Transcription | Summaries | Summary download |
|---|---|---|---|
| 8 GB | [`whisper-small-mlx`](https://huggingface.co/mlx-community/whisper-small-mlx) | [`google/gemma-4-e2b`](https://lmstudio.ai/models/google/gemma-4-e2b), or none | 4 GB |
| 16-24 GB | `whisper-large-v3-turbo` | [`google/gemma-4-12b`](https://lmstudio.ai/models/google/gemma-4-12b) | 7 GB |
| 32-36 GB | `whisper-large-v3-turbo` | [`google/gemma-4-26b-a4b`](https://lmstudio.ai/models/google/gemma-4-26b-a4b) (4-bit) | 16 GB |
| 48 GB or more | `whisper-large-v3-turbo` | [`gemma-4-26b-a4b-it`](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-8bit) (8-bit) | 28 GB |

`sesh-recap` was built and tested with the models in the last row, on a 64 GB M1 Max. `whisper-small-mlx` has had a short test. The other summary models are picked by size, so check their first summaries against the transcript.

### Download them

`sesh-recap setup` does it for you. It suggests models for your Mac's memory, downloads the ones you pick, and lists any you already have in LM Studio. Run it again any time to switch.

### Advanced: use other models

**Summaries:** download any chat model in LM Studio (press `⌘2` to search), then pick it in `sesh-recap setup`. To download from Hugging Face yourself, put the model in LM Studio's folder as `publisher/model`:

```bash
brew install hf
hf download mlx-community/gemma-4-26b-a4b-it-8bit \
  --local-dir ~/.lmstudio/models/mlx-community/gemma-4-26b-a4b-it-8bit
```

**Transcription:** in setup, choose "Another model" and enter a Hugging Face name or a folder. It must be a [Whisper model in MLX format](https://huggingface.co/collections/mlx-community/whisper). LM Studio can download Whisper models but can't run them, so an error when you load one there is normal. `sesh-recap` runs them itself.

## Use

1. **Get your therapist's OK to record.** Some places require it by law.
2. Put on headphones if you can, and quit other apps that make noise.
3. Join the call and run `sesh-recap record`.
4. Check that both names show `✓` once each of you has spoken.
5. When you're done, **press Enter twice**. The transcript and summary follow in a few minutes.
6. Run `sesh-recap last` to read the summary.

Keep the lid open and the Mac plugged in.

| Command | What it does |
|---|---|
| `sesh-recap record` | Record a session, then transcribe and summarize it |
| `sesh-recap last` | Open the newest summary |
| `sesh-recap transcribe [FILE]` | Redo a transcript, by default the newest |
| `sesh-recap summarize [FILE]` | Redo a summary, by default the newest |
| `sesh-recap setup` | Change settings and test your mic |
| `sesh-recap doctor` | Check that everything works |

See `man sesh-recap` for details.

## Your files

Each session is saved in `~/Documents/sesh-recap`, named by date and time:

```
2026-01-15_14-00-03.m4a          recording, about 20 MB for 45 minutes
2026-01-15_14-00-03.txt          transcript
2026-01-15_14-00-03.summary.md   summary
```

Only your Mac account can read them, and nothing is ever overwritten. **They are not encrypted beyond your disk's own encryption, so turn on FileVault.** Backups and synced folders, such as iCloud Documents, will copy them.

## What to expect

- **Transcripts are good, not perfect.** Expect some wrong names and missed words. Check the recording before relying on a quote.
- **Summaries can miss things that matter.** In testing, one skipped a point the two people disagreed on. A summary is a memory aid, not medical advice or a clinical record.
- **Headphones are best.** On speakers, `sesh-recap` removes your therapist's voice from your mic track. It works well, but small words can go missing when you both talk at once.
- **Speed:** on an M1 Max, a 45-minute session takes up to about 5 minutes to transcribe and 1 minute to summarize.
- **Memory:** `whisper-large-v3-turbo` uses about 4 GB and `whisper-small-mlx` about 2 GB. A summary model needs a little more than its download size.

**Not supported:** in-person sessions with one mic. With more than one other person on the call, they all share one name. Only English has been tested, and only on an M1 Max with macOS 14.

## Settings

Run `sesh-recap setup`, or edit `~/.config/sesh-recap/config.toml`:

| Setting | What it does |
|---|---|
| `folder` | Where sessions are saved |
| `me`, `therapist` | Names used in transcripts and summaries |
| `transcription_model` | A Whisper model in MLX format |
| `summary_model` | A chat model in LM Studio. Empty means no summaries |
| `prompt` | Your own summary prompt. Copy `prompt.txt` from this folder as a start |

## Troubleshooting

Run `sesh-recap doctor --test`. It checks everything and tells you how to fix what it finds.

- **Your summary model isn't in the setup list:** open LM Studio once, check that the model shows under My Models, then run setup again.
- **The Mac slows down or summarizing fails:** pick a smaller summary model.
- **Transcribing or summarizing failed:** the recording is safe. Run `sesh-recap transcribe` or `sesh-recap summarize` to try again.
- **Your therapist's words show up under your name:** use headphones or lower the volume.

## Update or remove

```bash
git pull && ./install.sh   # update
./uninstall.sh             # remove; your sessions are kept
```

## How it works

A small Swift program records your mic and the Mac's sound on separate channels, which is how `sesh-recap` knows who is speaking. [Whisper](https://github.com/openai/whisper) transcribes them through [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), and a chat model in LM Studio writes the summary. The rest is one Python script, `sesh-recap`.

To run the tests: `~/.local/share/sesh-recap/venv/bin/python test_sesh_recap.py`

[MIT license](LICENSE)
