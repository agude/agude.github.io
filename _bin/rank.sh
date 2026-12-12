#!/usr/bin/env bash
# Rebuild the book ranking state and open the ELO tool. The extractor keeps the
# recorded match history, so this is safe to run after every new review.
#
# The tool cannot load a file by itself. The state is copied to ~/Downloads
# (or $DOWNLOADS), where the browser's file picker opens.
set -euo pipefail
cd "$(dirname "$0")/.."

downloads="${DOWNLOADS:-$HOME/Downloads}"
tool="file://$(pwd -P)/_scripts/ranking/elo_calculator.html"

uv run _scripts/ranking/extract_book_data.py
mkdir -p "$downloads"
cp _scripts/ranking/book_ranking_state.json "$downloads/"
echo "Copied the ranking state to $downloads/book_ranking_state.json"

if opener="$(command -v xdg-open || command -v open)"; then
  "$opener" "$tool" > /dev/null 2>&1
else
  echo "Open this page in a browser: $tool"
fi
