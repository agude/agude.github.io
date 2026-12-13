#!/usr/bin/env bash
# Compare this checkout's production output with another revision's.
#
#   _bin/golden.sh REF [--edges] [--standard-site]
#
# Both trees are built with the same site.time, because the feeds and the
# sidebar show it, and with fresh caches. Every output byte is compared. The
# script prints each missing, extra, and changed path, and exits nonzero if
# there is one or if a build fails. When the output differs, it also saves a Git
# word diff under /tmp and prints its path. A word diff does not mark a change
# of whitespace alone, so the printed paths are the result, not the diff.
#
# --edges adds the content in _bin/golden_edges/ and builds drafts, future, and
# unpublished documents. --standard-site adds a publication map that names a
# post and a book review.
#
# REF needs only a Dockerfile, .ruby-version, and Gemfile.lock, so revisions
# from before the justfile work too.
# Tests: _scripts/tests/test_golden.py.
set -euo pipefail
cd "$(dirname "$0")/.."

ref=""
edges=false
standard_site=false
for argument in "$@"; do
    case $argument in
        --edges) edges=true ;;
        --standard-site) standard_site=true ;;
        -*) echo "ERROR: unknown option '$argument'. Use --edges or --standard-site." >&2; exit 2 ;;
        *)
            [[ -z $ref ]] || { echo 'ERROR: name one revision.' >&2; exit 2; }
            ref=$argument
            ;;
    esac
done
[[ -n $ref ]] || { echo 'Usage: just golden REF [--edges] [--standard-site]' >&2; exit 2; }
git rev-parse --verify --quiet "$ref^{commit}" > /dev/null ||
    { echo "ERROR: no such revision: $ref" >&2; exit 2; }

root=$(pwd -P)
mkdir -p .jekyll-cache
scratch=$(mktemp -d "$root/.jekyll-cache/golden.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

base="$scratch/base"
mkdir "$base"
git archive --format=tar "$ref" | tar -x -C "$base"
# Git archives give every file the commit time. jekyll-sitemap reads PDF mtimes.
find "$base" -type f -name '*.pdf' -print0 | while IFS= read -r -d '' pdf; do
    working_pdf="$root/${pdf#"$base/"}"
    if [[ -f "$working_pdf" ]]; then touch -r "$working_pdf" "$pdf"; fi
done
build_time=$(date -u '+%Y-%m-%dT%H:%M:%SZ')

render() (
    cd "$1"
    cache=$2
    mounts=()
    build_options=()
    mkdir -p .jekyll-cache "$cache"
    printf 'time: "%s"\n' "$build_time" > "$cache/golden.yml"
    if [[ $standard_site == true ]]; then
        # Docker needs a mount point in the read-only source. Stage the data so
        # a local publish map survives and Jekyll still reads its configured path.
        if [[ ! -d _data ]]; then
            mkdir _data
            trap 'rmdir _data' EXIT
        fi
        mkdir "$cache/_data"
        cp -R _data/. "$cache/_data/"
        rm -f "$cache/_data/standard_site.json"
        cp "$root/_bin/golden_standard_site.json" "$cache/_data/standard_site.json"
        mounts+=(--volume "$cache/_data:/workspace/_data:ro")
    fi
    if [[ $edges == true ]]; then
        build_options+=(--drafts --future --unpublished)
        for path in _posts _books _drafts books/authors books/series; do
            staged="$cache/edges/$path"
            mkdir -p "$staged"
            if [[ -d "$1/$path" ]]; then cp -R "$1/$path/." "$staged/"; fi
            cp -R "$root/_bin/golden_edges/$path/." "$staged/"
            if [[ "$path" == _drafts ]]; then
                # This existing draft references a deleted SVG and cannot build with --drafts.
                rm -f "$staged/2018-10-23-my_sons_colors.md"
            fi
            mounts+=(--volume "$staged:/workspace/$path:ro")
        done
    fi
    # Build each tree's own image, untagged: a revision with other dependencies
    # must not replace the image of this checkout.
    image=$("$root/_bin/build_image.sh" --source "$1" ruby)
    echo "Golden source: $1" >&2
    if ! docker run --rm --user "$(id -u):$(id -g)" --env HOME=/tmp --env JEKYLL_ENV=production \
        --volume "$1:/workspace:ro" --workdir /workspace ${mounts[@]+"${mounts[@]}"} \
        --volume "$cache:/workspace/.jekyll-cache" "$image" \
        bundle exec jekyll build --config _config.yml,.jekyll-cache/golden.yml \
        ${build_options[@]+"${build_options[@]}"} --destination .jekyll-cache/site \
        > "$cache/build.log" 2>&1; then
        cat "$cache/build.log" >&2
        exit 1
    fi
)

render "$base" "$scratch/before"
render "$root" "$scratch/after"

save_word_diff() (
    saved=$(mktemp /tmp/golden-diff.XXXXXXXX)
    cd "$scratch"
    # The built pages are one line each. Start a line at every tag, so the diff
    # shows the tags around a change instead of the whole page.
    printf '*.html diff=markup\n*.xml diff=markup\n' > attributes
    status=0
    git -c core.attributesFile="$scratch/attributes" \
        -c diff.markup.textconv="perl -pe 's/</\\n</g'" \
        diff --no-index --no-color --no-ext-diff --textconv --word-diff=plain \
        before/site after/site > "$saved" || status=$?
    # Git exits 1 when the trees differ, and higher when it fails.
    [[ $status -le 1 ]] || exit "$status"
    echo "Word diff: $saved" >&2
)

comparison=0
uv run --locked --project "$root/_scripts" python -m blog.diagnostics.golden_diff \
    "$scratch/before/site" "$scratch/after/site" || comparison=$?
# The comparison decides the exit status, even if saving the diff fails. It exits
# 1 for a difference. uv exits 2 if it cannot run the comparison.
if [[ $comparison -eq 1 ]]; then
    set +e
    (set -e; save_word_diff)
    [[ $? -eq 0 ]] || echo 'WARNING: could not save the word diff.' >&2
fi
exit "$comparison"
