# shellcheck shell=bash
# Source this file, then call `read_ruby_versions DIR`. It sets RUBY_VERSION and
# BUNDLER_VERSION to the versions that DIR pins, or fails.
#
# ruby/setup-ruby reads the same two files in CI. To change the Bundler version,
# edit the BUNDLED WITH line of Gemfile.lock and run `just lock`.
read_ruby_versions() {
  RUBY_VERSION="$(grep -v '^#' "$1/.ruby-version" | tr -d '[:space:]')"
  BUNDLER_VERSION="$(awk '/^BUNDLED WITH/ { getline; print $1 }' "$1/Gemfile.lock")"
  if [ -z "$RUBY_VERSION" ] || [ -z "$BUNDLER_VERSION" ]; then
    echo "ERROR: $1 must pin Ruby in .ruby-version and Bundler in Gemfile.lock." >&2
    return 1
  fi
}
