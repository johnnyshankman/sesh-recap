#!/bin/bash
# Removes sesh-recap. Recordings, transcripts, summaries and settings are kept.
set -euo pipefail
if pgrep -f "$HOME/.local/share/sesh-recap/capture" >/dev/null; then echo "sesh-recap is recording. Stop it first." >&2; exit 1; fi
rm -f "$HOME/.local/bin/sesh-recap" "$HOME/.local/share/man/man1/sesh-recap.1"
rm -rf "$HOME/.local/share/sesh-recap"
echo "Removed sesh-recap. Your sessions and ~/.config/sesh-recap were kept."
echo "Downloaded models are in ~/.cache/huggingface and LM Studio."
