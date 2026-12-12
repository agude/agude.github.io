#!/usr/bin/env bash
# Rehearse what the CI build job does on main after it publishes, without
# publishing. Run it with `make rehearse-publish` after changing a layout, the
# publisher, or the deploy workflow.
#
# In a scratch copy of this checkout it builds the site, runs every built-site
# check, and then, for each publication outcome, rebuilds in place, re-checks
# the site, and compares the two builds:
#   - a fixture map that names a post and a book review;
#   - an empty map;
#   - no map, as when a run skips the publisher.
#
# It uses no credentials. It does not exercise GitHub's permissions, locks, or
# Pages deployment, which only a real run can.
#
# Usage: _bin/rehearse_publish.sh DOCKER_IMAGE
set -euo pipefail

image=${1:?Use make rehearse-publish}
unset BSKY_HANDLE BSKY_APP_PASSWORD
root="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$root"

mkdir -p .jekyll-cache
scratch="$(mktemp -d "$root/.jekyll-cache/rehearsal.XXXXXXXX")"
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# Copy what Git tracks or would track, so a local publication map or an
# ignored file cannot change the result. tar reads the list itself: xargs could
# split it into several archives, and the reader stops after the first.
git ls-files -z --cached --others --exclude-standard | while IFS= read -r -d '' file; do
  if [ -e "$file" ] || [ -L "$file" ]; then printf '%s\0' "$file"; fi
done | tar -cf - --null -T - | tar -xf - -C "$scratch"
mkdir "$scratch/.jekyll-cache"
# Encoded images are only a cache.
if [ -d .jekyll-cache/image-derivatives ]; then
  cp -R .jekyll-cache/image-derivatives "$scratch/.jekyll-cache/"
fi

site_time="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
printf 'time: "%s"\n' "$site_time" > "$scratch/.jekyll-cache/build_time.yml"
map="$scratch/_data/standard_site.json"
checked="$scratch/.jekyll-cache/checked_site"

docker_run=(docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e JEKYLL_ENV=production
  -v "$scratch:/workspace" -w /workspace "$image" bundle exec)
export RUBY_RUN="${docker_run[*]} ruby"
export UV_PROJECT_ENVIRONMENT="$root/_scripts/.venv"

build() {
  echo "=== $1"
  "${docker_run[@]}" jekyll build --config _config.yml,.jekyll-cache/build_time.yml \
    > "$scratch/.jekyll-cache/build.log" 2>&1 || {
    cat "$scratch/.jekyll-cache/build.log" >&2
    return 1
  }
}

rebuild_and_compare() {
  local outcome=$1
  shift
  build "Rebuild: $outcome"
  "$scratch/_bin/check_built.sh" --site-time "$site_time" publication html feeds links
  python3 "$scratch/_scripts/diagnostics/compare_publication_builds.py" \
    "$checked" "$scratch/_site" "$@"
}

build "First build"
"$scratch/_bin/check_built.sh" --site-time "$site_time"
cp -R "$scratch/_site" "$checked"

mkdir -p "$scratch/_data"
cp _bin/golden_standard_site.json "$map"
rebuild_and_compare "two published pages" --map "$map"

echo '{}' > "$map"
rebuild_and_compare "empty map" --map "$map"

rm -- "$map"
rebuild_and_compare "publication skipped" --publication-skipped

echo "Rehearsal passed."
