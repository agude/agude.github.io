#!/usr/bin/env bash
# Check a site that is already built. just and CI both call this script, so the
# built-site checks are defined once.
#
#   _bin/check_built.sh                      # every check, on _site
#   _bin/check_built.sh links feeds          # only the named checks
#   _bin/check_built.sh --site-dir DIR ...   # another build in this checkout
#
# Checks:
#   publication  AT Protocol record paths match the built pages, both ways
#   html         every page has a doctype and no leaked front matter
#   ranking      the ranked list has every published review, under its rating
#   feeds        each feed is valid Atom XML with entries
#   links        html-proofer, heading outline, raw TeX, and SRI
#   images       responsive image sizes and lazy largest paints, in Chromium
#   calculator   exercise the local placement tool in the same Chromium install
#   colors       light and dark switching and text contrast, in Chromium
#
# --baseurl is the site's base path, which the browser checks need. --site-time
# is the build's fixed `time:`, which decides which documents are due.
#
# Every named check runs even if an earlier one fails, and the last line names
# the failures. The script never builds, publishes, or changes the site.
#
# The Ruby checks run through _bin/run_ruby.sh, which may mount only this
# checkout in a container, so DIR must be inside the checkout.
# Tests: _scripts/tests/test_check_built.py.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2

ALL_CHECKS=(publication ranking html feeds links images colors calculator)
site_dir=_site
baseurl=""
site_time=""
checks=()

is_check() {
  local name
  for name in "${ALL_CHECKS[@]}"; do
    [ "$1" != "$name" ] || return 0
  done
  return 1
}

usage_error() {
  echo "ERROR: $1" >&2
  exit 2
}

while [ $# -gt 0 ]; do
  case "$1" in
    --site-dir | --baseurl | --site-time)
      [ $# -ge 2 ] || usage_error "$1 needs a value."
      case "$1" in
        --site-dir) site_dir=$2 ;;
        --baseurl) baseurl=$2 ;;
        --site-time) site_time=$2 ;;
      esac
      shift 2
      ;;
    *)
      is_check "$1" || usage_error "unknown check '$1'. Choose from: ${ALL_CHECKS[*]}."
      checks+=("$1")
      shift
      ;;
  esac
done
if [ ${#checks[@]} -eq 0 ]; then
  checks=("${ALL_CHECKS[@]}")
fi

[ -f "$site_dir/index.html" ] || usage_error "$site_dir is not a built site (no index.html)."
# Ruby may run in a container that mounts the checkout elsewhere, so it needs a
# path relative to the checkout. The host checks run in _scripts/ and need an
# absolute one.
checkout="$(pwd -P)"
site_path="$(cd "$site_dir" && pwd -P)"
case "$site_path" in
  "$checkout"/*) site_dir="${site_path#"$checkout"/}" ;;
  *) usage_error "$site_dir is outside this checkout ($checkout)." ;;
esac

run_ruby() {
  _bin/run_ruby.sh bundle exec ruby "$@"
}

run_publication() {
  local arguments=(--posts-dir ../_posts --books-dir ../_books --site-dir "$site_path")
  [ -z "$site_time" ] || arguments+=(--site-time "$site_time")
  (cd _scripts && uv run --locked python -m blog.atproto.publish validate "${arguments[@]}")
}

# Install Chromium once, before the first browser check. GitHub's runners also
# need its system libraries.
browser_status=""
install_browser() {
  if [ -z "$browser_status" ]; then
    local options=(--only-shell)
    [ -z "${CI:-}" ] || options+=(--with-deps)
    (cd _scripts && uv run --locked --group browser playwright install "${options[@]}" chromium)
    browser_status=$?
  fi
  return "$browser_status"
}

run_browser_check() {
  install_browser &&
    (cd _scripts && uv run --locked --group browser python "ci/$1" "$site_path" --baseurl "$baseurl")
}

run_browser_tests() {
  install_browser &&
    (cd _scripts && uv run --locked --group browser pytest -q "tests/$1")
}

run_check() {
  case "$1" in
    publication) run_publication ;;
    ranking) uv run --locked --project _scripts blog ranking validate --site-dir "$site_path" ;;
    html) run_ruby _bin/check_html_structure.rb "$site_dir" ;;
    feeds) run_ruby _bin/check_feeds.rb "$site_dir" ;;
    links) run_ruby _bin/check_links.rb "$site_dir" ;;
    images) run_browser_check check_image_sizes.py ;;
    colors) run_browser_tests browser_color_scheme.py && run_browser_check check_color_scheme.py ;;
    calculator) run_browser_tests browser_calculator.py ;;
    *)
      echo "ERROR: no command is defined for check '$1'." >&2
      return 2
      ;;
  esac
}

failed=()
for check in "${checks[@]}"; do
  echo "--- check: $check"
  run_check "$check" || failed+=("$check")
done

if [ ${#failed[@]} -gt 0 ]; then
  echo "FAILED built-site checks: ${failed[*]}" >&2
  exit 1
fi
echo "Passed built-site checks: ${checks[*]}"
