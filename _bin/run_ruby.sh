#!/usr/bin/env bash
# Run a command in this checkout's Ruby environment.
#
#   _bin/run_ruby.sh bundle exec rubocop
#   _bin/run_ruby.sh --publish 4000:4000 bundle exec jekyll serve
#   _bin/run_ruby.sh --tty bash
#
# RUBY_MODE selects the environment:
#   docker   (default) a container with the checkout mounted at /workspace,
#            from an image that is brought up to date first
#   native   the Ruby already on this machine, as in CI
#
# The command runs in the root of the checkout, so pass it relative paths. In
# Docker it sees only the environment variables listed in FORWARDED.
# --publish and --tty are Docker options, so native mode rejects them.
# Tests: _scripts/tests/test_run_ruby.py.
set -euo pipefail
cd "$(dirname "$0")/.."

FORWARDED=(JEKYLL_ENV COVERAGE RAISE_EVENTS_FILE)

usage_error() {
  echo "ERROR: $1" >&2
  exit 2
}

docker_options=()
while [ $# -gt 0 ]; do
  case "$1" in
    --publish)
      [ $# -ge 2 ] || usage_error "--publish needs HOST:CONTAINER."
      docker_options+=(--publish "$2")
      shift 2
      ;;
    --tty)
      docker_options+=(--interactive --tty)
      shift
      ;;
    -*) usage_error "unknown option '$1'." ;;
    *) break ;;
  esac
done
[ $# -gt 0 ] || usage_error "name a command to run."

case "${RUBY_MODE:-docker}" in
  native)
    [ ${#docker_options[@]} -eq 0 ] || usage_error "RUBY_MODE=native cannot use Docker options."
    exec "$@"
    ;;
  docker)
    image="$(_bin/build_image.sh ruby)"
    for name in "${FORWARDED[@]}"; do
      docker_options+=(--env "$name")
    done
    # Run as the host user, so files written to the checkout are not root's.
    # That user has no home directory in the image.
    exec docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp \
      --volume "$(pwd -P):/workspace" --workdir /workspace \
      "${docker_options[@]}" "$image" "$@"
    ;;
  *) usage_error "RUBY_MODE must be 'docker' or 'native', not '$RUBY_MODE'." ;;
esac
