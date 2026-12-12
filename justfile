# Task runner for alexgude.com. Run `just` to list the recipes.
#
# Recipes name and compose tasks; scripts hold the logic, and their headers
# hold the detail. Ruby runs through _bin/run_ruby.sh: in Docker here, and
# natively in CI, which sets RUBY_MODE=native. Python runs through uv.

set shell := ["bash", "-euo", "pipefail", "-c"]
set positional-arguments

ruby := "_bin/run_ruby.sh bundle exec"
python := "uv run --locked --project _scripts"

# List the recipes.
[private]
default:
    @just --list --unsorted

# --- Site ---

# Serve the site with live reload. Options: --drafts, --port, --livereload-port.
[group('site')]
serve *options:
    _bin/serve.sh "$@"

# Build the production site into a fresh _site/. Options: --site-time, --baseurl.
[group('site')]
build *options:
    _bin/build_site.sh "$@"

# Build with Liquid profiling and print the slowest templates.
[group('site')]
profile:
    _bin/run_ruby.sh ruby _bin/prepare_build.rb profile
    {{ ruby }} jekyll build --profile --config _config.yml,.jekyll-cache/profile.yml

# Remove the built site, every cache, and the coverage report.
[group('site')]
clean:
    {{ ruby }} jekyll clean
    _bin/run_ruby.sh rm -rf _coverage

# Compare production output with a Git revision. Options: --edges, --standard-site.
[group('site')]
golden ref *options:
    _bin/golden.sh "$@"

# --- Checks ---

# Run everything to pass before merging: source checks, a build, and its checks.
[group('check')]
check: check-source build check-built

# Run the linters, the tests, and the checks that read source files.
[group('check')]
check-source: lint test check-refs check-liquid check-publish

# Check an existing build: every check, or the named ones. Options: --site-dir.
[group('check')]
check-built *checks:
    _bin/check_built.sh "$@"

# Build the site, then check links, headings, TeX, and script integrity.
[group('check')]
check-links: build (check-built "links")

# Build the site, then measure responsive images in Chromium.
[group('check')]
check-images: build (check-built "images")

# Build the site, then check color schemes and contrast in Chromium.
[group('check')]
check-colors: build (check-built "colors")

# Find undefined, duplicate, and orphaned Markdown reference links.
[group('check')]
check-refs:
    {{ ruby }} ruby _bin/check_reference_links.rb

# Render every document with strict Liquid.
[group('check')]
check-liquid:
    {{ ruby }} ruby _bin/check_strict.rb

# Check that every post and review can be published to AT Protocol.
[group('check')]
check-publish:
    {{ python }} python _scripts/atproto/publish.py validate --posts-dir _posts --books-dir _books

# Show what a merge would publish. Reads public records from bsky.social.
[group('check')]
preview-publish:
    {{ python }} python _scripts/atproto/publish.py publish --dry-run \
        --posts-dir _posts --books-dir _books --data-out .jekyll-cache/preview_standard_site.json

# Rehearse CI's rebuild after publication, without credentials.
[group('check')]
rehearse-publish:
    _bin/rehearse_publish.sh

# --- Code ---

# Run the read-only linters and formatting checks.
[group('code')]
lint: lint-ruby lint-python

# Lint Ruby with RuboCop.
[group('code')]
lint-ruby:
    {{ ruby }} rubocop

# Lint Python with Ruff and check its formatting.
[group('code')]
lint-python:
    cd _scripts && uv run --locked ruff check ..
    cd _scripts && uv run --locked ruff format --check ..

# Format the named files, or all Ruby and Python. Markdown must be named.
[group('code')]
format *files:
    _bin/format.sh "$@"

# Run the Ruby and Python tests.
[group('code')]
test: test-ruby test-python

# Run the Ruby tests, or only the named files.
[group('code')]
test-ruby *files:
    {{ ruby }} ruby _bin/run_tests.rb "$@"

# Run the Python tests, or only the named files. Other arguments go to pytest.
[group('code')]
test-python *args:
    _bin/test_python.sh "$@"

# Run the Ruby tests and list the lines and branches they miss.
[group('code')]
coverage *files:
    _bin/run_ruby.sh rm -rf _coverage
    COVERAGE=1 {{ ruby }} ruby _bin/run_tests.rb "$@"
    _bin/run_ruby.sh ruby _bin/coverage_summary.rb

# Run one property suite. Options: --profile, --filter, --seed, --cases, --stats.
[group('code')]
test-properties suite *options:
    {{ ruby }} ruby _bin/run_properties.rb "$@"

# Run Mutant on one property suite. Options: --tests, --seed, --property-seed.
[group('code')]
test-mutations suite *options:
    {{ ruby }} ruby _bin/run_mutations.rb "$@"

# Run mutmut on the AT Protocol publisher, or on the mutants matching a glob.
[group('code')]
test-mutations-python *glob:
    _bin/test_mutations_python.sh "$@"

# List every line in _plugins/ that raises.
[group('code')]
raise-sites:
    {{ ruby }} ruby _tests/support/raise_sites.rb

# List code objects that carry a documentation tag, or match a YARD query.
[group('code')]
doc-index *query:
    {{ ruby }} ruby _bin/docs.rb index "$@"

# Print the documentation of one code object, such as 'Class#method'.
[group('code')]
doc-show object:
    {{ ruby }} ruby _bin/docs.rb show "$@"

# --- Tools ---

# Paths are relative to the directory you run it from, not to the checkout.
#
# Run a command from the blog package, such as `just blog book --help`.
[group('tools')]
[no-cd]
[no-exit-message]
blog *args:
    @uv run --locked --project "{{ justfile_directory() }}/_scripts" blog "$@"

# List the Python scripts that are not yet `just blog` commands.
[group('tools')]
scripts:
    @uv run _scripts/list_scripts.py

# Rebuild the book ranking state, keeping its votes, and open the tool. Option: --replace.
[group('tools')]
rank *options:
    {{ python }} blog ranking extract
    {{ python }} blog ranking export "${DOWNLOADS:-$HOME/Downloads}" "$@"
    @echo "In the tool, load book_ranking_state.json from ${DOWNLOADS:-$HOME/Downloads}."
    {{ if os() == "macos" { "open" } else { "xdg-open" } }} _scripts/ranking/elo_calculator.html

# Open a shell in the Ruby container.
[group('tools')]
shell:
    _bin/run_ruby.sh --tty bash

# --- Setup ---

# Install the locked Python tools and build the Docker images.
[group('setup')]
sync:
    uv sync --locked --project _scripts
    _bin/build_image.sh ruby
    _bin/build_image.sh prettier

# Install the pre-commit hook. Rerun it after the hook script changes.
[group('setup')]
hooks-install: sync
    _bin/install_hook.sh

# Rebuild the Docker images without the cache.
[group('setup')]
rebuild-images:
    _bin/build_image.sh --no-cache ruby
    _bin/build_image.sh --no-cache prettier

# Update both lockfiles after a dependency change, keeping other versions.
[group('setup')]
lock:
    _bin/lock_gems.sh
    uv lock --project _scripts

# Update every gem to its newest allowed version.
[group('setup')]
update-gems:
    _bin/lock_gems.sh --update
