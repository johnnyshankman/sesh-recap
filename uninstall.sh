#!/bin/bash
# Removes dictate. Recordings, transcripts, summaries and settings are kept.
set -euo pipefail
if pgrep -f "$HOME/.local/share/dictate/capture" >/dev/null; then echo "dictate is recording. Stop it first." >&2; exit 1; fi
rm -f "$HOME/.local/bin/dictate" "$HOME/.local/share/man/man1/dictate.1"
rm -rf "$HOME/.local/share/dictate"
echo "Removed dictate. Your sessions and ~/.config/dictate were kept."
echo "Downloaded models are in ~/.cache/huggingface and LM Studio."
