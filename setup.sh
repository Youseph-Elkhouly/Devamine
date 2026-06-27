#!/bin/zsh
# Finds the Google credentials JSON in Downloads and copies it here.

SRC=$(find ~/Downloads -name "client_secret_*.json" | head -1)

if [[ -z "$SRC" ]]; then
  echo "❌ No client_secret_*.json found in ~/Downloads"
  exit 1
fi

cp "$SRC" "$(dirname "$0")/credentials.json"
echo "✅ Copied $(basename $SRC) → credentials.json"
echo "👉 Now run: python3 server.py"
