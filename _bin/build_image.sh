#!/usr/bin/env bash
# Build a Docker image and print its ID. Docker's layer cache decides whether
# there is anything to do, so callers build before every use: a changed input or
# a pruned image is rebuilt, and a warm call takes about 0.1 s.
#
#   _bin/build_image.sh ruby|prettier       # this checkout's image, and its tag
#   _bin/build_image.sh --no-cache ruby     # rebuild every layer
#   _bin/build_image.sh --source DIR ruby   # another source tree's Ruby image
#
# Only the files an image uses are sent to Docker. --source sends the whole
# tree, because older Dockerfiles copy it, and leaves the tag alone.
# Tests: _scripts/tests/test_run_ruby.py.
set -euo pipefail
cd "$(dirname "$0")/.."

usage_error() {
  echo "ERROR: $1" >&2
  echo "Usage: _bin/build_image.sh [--no-cache] [--source DIR] ruby|prettier" >&2
  exit 2
}

options=()
source_dir=""
image=""
while [ $# -gt 0 ]; do
  case "$1" in
    --no-cache) options+=(--no-cache) ;;
    --source)
      [ $# -ge 2 ] || usage_error "--source needs a directory."
      source_dir=$2
      shift
      ;;
    ruby | prettier)
      [ -z "$image" ] || usage_error "name one image."
      image=$1
      ;;
    *) usage_error "unknown argument '$1'." ;;
  esac
  shift
done
[ -n "$image" ] || usage_error "name an image."

scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT

tag="$image-image-agude"
files=(Dockerfile.prettier)
dockerfile=Dockerfile.prettier
if [ "$image" = ruby ]; then
  tag=jekyll-image-agude
  files=(Dockerfile Gemfile Gemfile.lock .ruby-version)
  dockerfile=Dockerfile
  versions="${source_dir:-.}"
  ruby_version="$(grep -v '^#' "$versions/.ruby-version" | tr -d '[:space:]')"
  # ruby/setup-ruby reads the Bundler version from the same line in CI.
  bundler_version="$(awk '/^BUNDLED WITH/ { getline; print $1 }' "$versions/Gemfile.lock")"
  [ -n "$ruby_version" ] || usage_error "$versions/.ruby-version names no version."
  [ -n "$bundler_version" ] || usage_error "$versions/Gemfile.lock has no BUNDLED WITH version."
  options+=(--build-arg "RUBY_VERSION=$ruby_version" --build-arg "BUNDLER_VERSION=$bundler_version")
fi

if [ -n "$source_dir" ]; then
  context=$source_dir
else
  context="$scratch/context"
  mkdir "$context"
  cp "${files[@]}" "$context/"
  options+=(--tag "$tag")
  docker image inspect "$tag" > /dev/null 2>&1 ||
    echo "Building the $image image. The first build can take a few minutes." >&2
fi

# Docker prints build errors and unrelated warnings to stderr; show them only
# when the build fails.
if ! docker build --quiet ${options[@]+"${options[@]}"} --file "$context/$dockerfile" "$context" \
  2> "$scratch/errors"; then
  cat "$scratch/errors" >&2
  echo "ERROR: could not build the $image image." >&2
  exit 1
fi
