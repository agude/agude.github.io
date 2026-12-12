#!/usr/bin/env bash
# Regenerate Gemfile.lock in the base Ruby image, with the Ruby and Bundler
# versions that .ruby-version and the lockfile pin.
#
#   _bin/lock_gems.sh             # resolve Gemfile changes, keep other versions
#   _bin/lock_gems.sh --update    # also update every gem
#
# The site's own image cannot do this: it needs a lockfile that already matches.
set -euo pipefail
cd "$(dirname "$0")/.."
. _bin/ruby_versions.sh

case "$*" in
  "" | --update) ;;
  *)
    echo "ERROR: the only option is --update." >&2
    exit 2
    ;;
esac

read_ruby_versions .
docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp \
  --volume "$(pwd -P):/workspace" --workdir /workspace "ruby:$RUBY_VERSION" \
  sh -euc 'gem install bundler -v "$1" --no-document; shift; bundle lock --normalize-platforms "$@"' \
  lock "$BUNDLER_VERSION" "$@"
