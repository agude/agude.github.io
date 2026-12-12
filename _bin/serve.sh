#!/usr/bin/env bash
# Serve the site from Docker with live reload.
#
#   _bin/serve.sh [--drafts] [--port PORT] [--livereload-port PORT]
#
# --drafts also shows drafts and future posts, and keeps its own cache. Set both
# ports to run a second preview at once, for example from another worktree. The
# LiveReload port is passed to Jekyll too, because the script that Jekyll adds
# to each page connects to it from the browser.
#
# Do not pass `--host` to Jekyll: it would set site.url to http://0.0.0.0:4000,
# which browsers block. _config_docker.yml sets the host and an empty url.
#
# Docker on macOS does not forward file-change events into the container, so
# Jekyll polls for changes.
set -euo pipefail
cd "$(dirname "$0")/.."

mode=serve
port=4000
livereload_port=35729
drafts=()
while [ $# -gt 0 ]; do
  case "$1" in
    --drafts)
      mode=serve-drafts
      drafts=(--drafts --future)
      ;;
    --port | --livereload-port)
      [[ "${2:-}" =~ ^[0-9]+$ ]] || {
        echo "ERROR: $1 needs a port number." >&2
        exit 2
      }
      if [ "$1" = --port ]; then port=$2; else livereload_port=$2; fi
      shift
      ;;
    *)
      echo "ERROR: unknown option '$1'. Use --drafts, --port, or --livereload-port." >&2
      exit 2
      ;;
  esac
  shift
done

_bin/run_ruby.sh ruby _bin/prepare_build.rb "$mode"
echo "Serving the site at http://localhost:$port"
export JEKYLL_ENV=docker
exec _bin/run_ruby.sh --publish "$port:4000" --publish "$livereload_port:$livereload_port" \
  bundle exec jekyll serve \
  --config "_config.yml,_config_docker.yml,.jekyll-cache/$mode.yml" ${drafts[@]+"${drafts[@]}"} \
  --watch --force_polling --incremental --livereload --livereload-port "$livereload_port"
