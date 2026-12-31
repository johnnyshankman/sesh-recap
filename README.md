# dictate

Keep track of your therapy sessions. `dictate` records a session you have over video call, writes down who said what, and gives you a summary to look back on.

**Everything stays on your Mac.** No account, no cloud, no subscription. Once the models are downloaded, it works offline.

```
$ dictate record
Press Enter twice to stop.
● 12:34   Me ✓   Therapist ✓
```

## Install

You need a Mac with Apple silicon (M1 or newer) and macOS 14 or newer.

```bash
xcode-select --install
brew install ffmpeg python@3.13
git clone https://github.com/johnnyshankman/dictate.git
cd dictate
./install.sh
```

This starts a short setup that picks a save folder and models, then tests your mic. It downloads about 3 GB in total.

**For summaries**, first install [LM Studio](https://lmstudio.ai) and download a chat model in it. You can skip this and add it later with `dictate setup`.

macOS will ask for two permissions for your terminal app: **Microphone**, and **Screen Recording**, which is how macOS lets it hear the call. No video is kept. Quit and reopen the terminal after allowing them.

## Use

1. **Get your therapist's OK to record.** Some places require it by law.
2. Put on headphones if you can, and quit other apps that make noise.
3. Join the call and run `dictate record`.
4. Check that both names show `✓` once each of you has spoken.
5. When you're done, **press Enter twice**. The transcript and summary follow in a few minutes.
6. Run `dictate last` to read the summary.

Keep the lid open and the Mac plugged in.

| Command | What it does |
|---|---|
| `dictate record` | Record a session, then transcribe and summarize it |
| `dictate last` | Open the newest summary |
| `dictate transcribe [FILE]` | Redo a transcript, by default the newest |
| `dictate summarize [FILE]` | Redo a summary, by default the newest |
| `dictate setup` | Change settings and test your mic |
| `dictate doctor` | Check that everything works |

See `man dictate` for details.

## In-person sessions (experimental)

If you recorded a session with one mic, such as an iPhone voice memo, `dictate` can guess who is speaking by voice. Install the extra once, then use it on the recording:

```bash
./install.sh --one-mic
dictate transcribe --one-mic memo.m4a
dictate summarize memo.txt
```

It assumes your therapist speaks first. If the names come out swapped, add `--first me`.

- **Expect some mistakes,** mostly in the first minute while it learns the voices, on short replies, and when you overlap. On real meetings recorded by one tabletop mic, it got 95-98% of speech right in recordings of 9 to 49 minutes. The worst 3-minute clip was 83%.
- **Two people only.**
- **For video calls, use `dictate record`.** It records each side separately, which is more accurate.

It uses NVIDIA's Sortformer v2.1 speaker model (236 MB, downloaded on first use), under the NVIDIA Open Model License.

## Your files

Each session is saved in `~/Documents/dictate`, named by date and time:

```
2026-01-15_14-00-03.m4a          recording, about 20 MB for 45 minutes
2026-01-15_14-00-03.txt          transcript
2026-01-15_14-00-03.summary.md   summary
```

Only your Mac account can read them, and nothing is ever overwritten. **They are not encrypted beyond your disk's own encryption, so turn on FileVault.** Backups and synced folders, such as iCloud Documents, will copy them.

## What to expect

- **Transcripts are good, not perfect.** Expect some wrong names and missed words. Check the recording before relying on a quote.
- **Summaries can miss things that matter.** In testing, one skipped a point the two people disagreed on. A summary is a memory aid, not medical advice or a clinical record.
- **Headphones are best.** On speakers, `dictate` removes your therapist's voice from your mic track. It works well, but small words can go missing when you both talk at once.
- **Speed:** on an M1 Max, a 45-minute session takes up to about 5 minutes to transcribe and 1 minute to summarize.
- **Memory:** the default transcription model uses about 4 GB. Setup marks summary models that may be too big for your Mac. `gemma-4-26b-a4b-it`, which the prompt was written for, needs about 28 GB free.

**Limits:** with more than one other person on the call, they all share one name. Only English has been tested, and only on an M1 Max with macOS 14.

## Settings

Run `dictate setup`, or edit `~/.config/dictate/config.toml`:

| Setting | What it does |
|---|---|
| `folder` | Where sessions are saved |
| `me`, `therapist` | Names used in transcripts and summaries |
| `transcription_model` | A Whisper model in MLX format |
| `summary_model` | A chat model in LM Studio. Empty means no summaries |
| `prompt` | Your own summary prompt. Copy `prompt.txt` from this folder as a start |

## Something wrong?

Run `dictate doctor --test`. It checks everything and tells you how to fix what it finds.

- **Transcribing or summarizing failed:** the recording is safe. Run `dictate transcribe` or `dictate summarize` to try again.
- **Your therapist's words show up under your name:** use headphones or lower the volume.

## Update or remove

```bash
git pull && ./install.sh   # update
./uninstall.sh             # remove; your sessions are kept
```

## How it works

A small Swift program records your mic and the Mac's sound on separate channels, which is how `dictate` knows who is speaking. [Whisper](https://github.com/openai/whisper) transcribes them through [mlx-whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper), and a chat model in LM Studio writes the summary. The rest is one Python script, `dictate`.

To run the tests: `~/.local/share/dictate/venv/bin/python test_dictate.py`

[MIT license](LICENSE)
