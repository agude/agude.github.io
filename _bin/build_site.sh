#!/usr/bin/env bash
# Build the production site into a fresh _site/. Local builds, the publication
# rehearsal, and both CI builds use this script.
#
#   _bin/build_site.sh [--site-time TIME] [--baseurl PATH]
#
# --site-time fixes Jekyll's `time:`, which decides which documents are due. CI
# gives its two builds and the publisher the same time, so they agree.
set -euo pipefail
cd "$(dirname "$0")/.."

config=_config.yml,.jekyll-cache/production.yml
site_time=""
options=()
while [ $# -gt 0 ]; do
  case "$1" in
    --site-time | --baseurl)
      [ $# -ge 2 ] || {
        echo "ERROR: $1 needs a value." >&2
        exit 2
      }
      if [ "$1" = --site-time ]; then site_time=$2; else options+=(--baseurl "$2"); fi
      shift 2
      ;;
    *)
      echo "ERROR: unknown option '$1'. Use --site-time or --baseurl." >&2
      exit 2
      ;;
  esac
done

_bin/run_ruby.sh ruby _bin/prepare_build.rb production
if [ -n "$site_time" ]; then
  printf 'time: "%s"\n' "$site_time" > .jekyll-cache/site_time.yml
  config="$config,.jekyll-cache/site_time.yml"
fi
export JEKYLL_ENV=production
exec _bin/run_ruby.sh bundle exec jekyll build --config "$config" ${options[@]+"${options[@]}"}
