#!/bin/bash
# Installs or updates sesh-recap for the current user. Safe to run again.
# --one-mic also installs the experimental speaker labels for single-mic recordings.
set -euo pipefail
cd "$(dirname "$0")"

BIN="$HOME/.local/bin"
SHARE="$HOME/.local/share/sesh-recap"
MAN="$HOME/.local/share/man/man1"
fail() { echo "$1" >&2; exit 1; }

[ "$(uname -sm)" = "Darwin arm64" ] || fail "sesh-recap needs a Mac with Apple silicon (M1 or newer)."
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || fail "sesh-recap needs macOS 14 or newer."
xcrun --find swiftc >/dev/null 2>&1 || fail "Missing Apple's command line tools. Run: xcode-select --install"
command -v ffmpeg >/dev/null || fail "Missing ffmpeg. Run: brew install ffmpeg"
PYTHON=""
for p in python3 python3.13 python3.12 python3.14; do
  if "$p" -c 'import sys; sys.exit(not (3, 12) <= sys.version_info[:2] <= (3, 14))' 2>/dev/null; then PYTHON="$p"; break; fi
done
[ -n "$PYTHON" ] || fail "Needs Python 3.12, 3.13 or 3.14. Run: brew install python@3.13"
if pgrep -f "$SHARE/capture" >/dev/null; then fail "sesh-recap is recording. Stop it first."; fi

mkdir -p "$BIN" "$SHARE" "$MAN"
echo "Installing packages (about 1.2 GB the first time)..."
"$SHARE/venv/bin/python" -c '' 2>/dev/null || "$PYTHON" -m venv --clear "$SHARE/venv"
"$SHARE/venv/bin/python" -m pip install -q --disable-pip-version-check -r requirements.txt
if [ "${1:-}" = "--one-mic" ]; then
  echo "Installing the single-mic extra..."
  "$SHARE/venv/bin/python" -m pip install -q -U 'pip>=26.3'   # older pip can't read mlx-audio's requirements
  "$SHARE/venv/bin/python" -m pip install -q -r requirements.txt -r requirements-one-mic.txt
fi

echo "Building the recorder..."
swiftc -O -o "$SHARE/capture.new" capture.swift
mv "$SHARE/capture.new" "$SHARE/capture"
cp prompt.txt "$SHARE/prompt.txt"
cp sesh-recap.1 "$MAN/sesh-recap.1"
{ echo "#!$SHARE/venv/bin/python"; tail -n +2 sesh-recap; } > "$BIN/sesh-recap.new"
chmod +x "$BIN/sesh-recap.new"
mv "$BIN/sesh-recap.new" "$BIN/sesh-recap"
echo "Installed $("$BIN/sesh-recap" --version)"

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) echo "Add this line to ~/.zshrc, then open a new terminal:"
     echo "  export PATH=\"\$HOME/.local/bin:\$PATH\"" ;;
esac
if [ ! -f "$HOME/.config/sesh-recap/config.toml" ] && [ -t 0 ]; then
  echo
  "$BIN/sesh-recap" setup
fi
