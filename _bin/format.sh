#!/usr/bin/env bash
# Format files in place: Ruby with RuboCop, Python with Ruff, and Markdown with
# Prettier.
#
#   _bin/format.sh            # all Ruby and Python
#   _bin/format.sh FILE...    # only the named files
#
# Markdown is formatted only when it is named. Formatting every Markdown file
# would rewrite files that a change does not touch. Prettier skips a file it
# reaches through a symbolic link, so pass .agents/skills/ paths, not
# .claude/skills/.
#
# RuboCop and Ruff exit nonzero when they leave a problem they cannot fix.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2

ruby=()
python=()
markdown=()
for file in "$@"; do
  if [ ! -f "$file" ]; then
    echo "ERROR: no such file: $file" >&2
    exit 2
  fi
  case "$file" in
    *.rb) ruby+=("$file") ;;
    *.py) python+=("$PWD/$file") ;;
    *.md) markdown+=("$file") ;;
    *)
      echo "ERROR: no formatter for $file" >&2
      exit 2
      ;;
  esac
done

status=0
if [ $# -eq 0 ] || [ ${#ruby[@]} -gt 0 ]; then
  _bin/run_ruby.sh bundle exec rubocop --autocorrect ${ruby[@]+"${ruby[@]}"} || status=1
fi
if [ $# -eq 0 ] || [ ${#python[@]} -gt 0 ]; then
  [ $# -gt 0 ] || python=("$PWD")
  # Ruff's settings and relative excludes resolve from _scripts/.
  (cd _scripts && uv run --locked ruff check --fix "${python[@]}") || status=1
  (cd _scripts && uv run --locked ruff format "${python[@]}") || status=1
fi
if [ ${#markdown[@]} -gt 0 ]; then
  image="$(_bin/build_image.sh prettier)" &&
    docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp \
      --volume "$(pwd -P):/workspace" --workdir /workspace \
      "$image" prettier --write "${markdown[@]}" || status=1
fi
exit "$status"
