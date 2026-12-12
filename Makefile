# Makefile
IMAGE ?= jekyll-image-agude
PRETTIER_IMAGE := prettier-image-agude
MOUNT := /workspace

# Define Ruby version by reading .ruby-version file, ignoring comments/whitespace
RUBY_VERSION := $(shell grep -v '^\#' .ruby-version)

# Read the Bundler version from the BUNDLED WITH line of Gemfile.lock, the
# same source ruby/setup-ruby uses in CI. Gemfile.lock is an image
# prerequisite, so changing the version rebuilds the image. To change it,
# edit that line and run `make lock`.
BUNDLER_VERSION := $(shell awk '/^BUNDLED WITH/ { getline; print $$1 }' Gemfile.lock)
ifeq ($(BUNDLER_VERSION),)
$(error Could not read the BUNDLED WITH version from Gemfile.lock)
endif

# Define base image using the determined Ruby version
BASE_RUBY_IMAGE := ruby:$(RUBY_VERSION)

# Get the current user's UID and GID to run Docker commands as the host user.
# This prevents Docker from creating files (e.g., _site, coverage) as root.
# We also set HOME=/tmp to give the user a writable home directory inside the
# container, which prevents certain permission errors with Jekyll and Bundler.
USER_ID := $(shell id -u)
GROUP_ID := $(shell id -g)
DOCKER_RUN_OPTS := --user $(USER_ID):$(GROUP_ID) -e HOME=/tmp

# Host ports for `make serve` and `make serve-drafts`. Override both to run a
# second server at once, e.g. from another worktree:
#   make serve PORT=4001 LIVERELOAD_PORT=35730
# The LiveReload port is passed to Jekyll too, because the injected client
# script connects to it from the browser.
PORT ?= 4000
LIVERELOAD_PORT ?= 35729

# Define reusable Docker run command to reduce boilerplate
DOCKER_RUN = docker run --rm $(DOCKER_RUN_OPTS) $(COVERAGE_ENV) -v $(PWD):$(MOUNT) -w $(MOUNT) $(IMAGE)

# Allow overriding the test file/pattern via command line.
# Defaults to finding all 'test_*.rb' files in the '_tests' directory,
# excluding 'test_helper.rb' itself.
# Example usage:
#   make test
#   make test TEST=_tests/plugins/test_link_cache_generator.rb
#   make test TEST=$$(find _tests/plugins/utils -name 'test_*.rb')
TEST ?= $(shell find _tests -type f -name 'test_*.rb' -not -name 'test_helper.rb')

# A TEST given on the command line runs a subset, whose coverage cannot meet
# the full-suite threshold; test_helper.rb skips the threshold when
# COVERAGE_PARTIAL is set.
COVERAGE_ENV := $(if $(filter command line,$(origin TEST)),-e COVERAGE_PARTIAL=1)

# Ruby discovery defaults. A seed override lets a failing run be replayed.
TARGET ?= html
PROFILE ?= quick
CASES ?= $(if $(filter discovery,$(PROFILE)),1000,100)
# Mutation runs: 'all' loads every test file; 'examples' drops the *_properties
# files and skips inline property tests.
TESTS ?= all
# Seed for the Minitest order in mutation runs. Mutant's kill for a mutant
# depends on which test runs first, so every run uses this fixed seed.
MUTATION_SEED ?= 1

# Where 'make rank' drops the ranking state file. The ELO tools have no
# localStorage or query-param loading; the file gets picked through the page's
# file input, so it needs to sit somewhere the browser file picker opens into.
DOWNLOADS ?= $(HOME)/Downloads

# Ranking state file and the browser tool that consumes it.
RANKING_STATE := _scripts/ranking/book_ranking_state.json
RANKING_TOOL := _scripts/ranking/elo_calculator.html

# Portable "open this in the desktop default application".
OPEN := $(shell command -v xdg-open 2>/dev/null || command -v open 2>/dev/null)

# Tier 1: Daily drivers
.PHONY: serve build test test-scripts lint lint-scripts format-scripts clean debug scripts

# Tier 2: Command variants
.PHONY: serve-drafts serve-profile test-cov test-summary lint-fix check-links check-html check-feeds check-refs check-liquid check-images check-colors doc-index doc-show

# Tier 3: Domain operations
.PHONY: image-build image-rebuild deps-lock hooks-install prettier-image-build prettier-image-rebuild format-md prettier rank

# Internal targets
.PHONY: all clean-coverage

# Tier 4: Backward compatibility aliases
.PHONY: image refresh coverage coverage-summary lock drafts profile check check-strict install-hook format-all

all: serve

# Manual target to update Gemfile.lock using the correct base Docker image and Bundler version.
# Uses 'bundle lock --update --normalize-platforms' to regenerate the lockfile.
deps-lock: .ruby-version # Dependency on .ruby-version
	@echo "Updating and normalizing Gemfile.lock using Docker ($(BASE_RUBY_IMAGE) with Bundler $(BUNDLER_VERSION))..."
	@echo "Running 'bundle lock --update --normalize-platforms' inside container..." # Updated echo
	@docker run --rm \
		$(DOCKER_RUN_OPTS) \
		-v $(PWD):$(MOUNT) \
		-w $(MOUNT) \
		$(BASE_RUBY_IMAGE) \
		/bin/bash -c "echo 'Installing Bundler $(BUNDLER_VERSION)...' && \
		              gem install bundler -v $(BUNDLER_VERSION) --no-document && \
		              echo 'Running bundle lock --update --normalize-platforms...' && \
		              bundle lock --update --normalize-platforms"
	@echo "Gemfile.lock updated and normalized successfully. Please commit Gemfile, Gemfile.lock, and .ruby-version."

# Build the Docker image using '.' as build context.
# Pass the Ruby and Bundler versions as build arguments.
# Uses a stamp file (same pattern as .prettier-image.stamp) so `docker build`
# only runs when the Dockerfile or dependency manifests actually change.
# Without it every target that depends on image-build paid ~40 lines of
# BuildKit output just to confirm a cache hit.
.jekyll-image.stamp: Dockerfile Gemfile Gemfile.lock .ruby-version
	@echo "Building Docker image $(IMAGE) using Ruby $(RUBY_VERSION) and Bundler $(BUNDLER_VERSION)..."
	@if [ ! -f .dockerignore ]; then \
		echo "Warning: .dockerignore file not found. Build context might be large or include unwanted files."; \
	fi
	@docker build \
	    --build-arg RUBY_VERSION=$(RUBY_VERSION) \
	    --build-arg BUNDLER_VERSION=$(BUNDLER_VERSION) \
	    . -f Dockerfile -t $(IMAGE)
	@touch .jekyll-image.stamp

# The stamp can outlive the image (docker system prune), which would turn
# every later target into an opaque "Unable to find image" failure. Rebuild
# instead of failing.
image-build: .jekyll-image.stamp
	@docker image inspect $(IMAGE) >/dev/null 2>&1 || { \
		rm -f .jekyll-image.stamp; \
		$(MAKE) --no-print-directory .jekyll-image.stamp; \
	}

# Rebuild the Docker image without cache.
image-rebuild: Dockerfile Gemfile Gemfile.lock .ruby-version
	@echo "Rebuilding Docker image $(IMAGE) with --no-cache using Ruby $(RUBY_VERSION) and Bundler $(BUNDLER_VERSION)..."
	@if [ ! -f .dockerignore ]; then \
		echo "Warning: .dockerignore file not found. Build context might be large or include unwanted files."; \
	fi
	@docker build \
	    --build-arg RUBY_VERSION=$(RUBY_VERSION) \
	    --build-arg BUNDLER_VERSION=$(BUNDLER_VERSION) \
	    --no-cache . -f Dockerfile -t $(IMAGE)
	@touch .jekyll-image.stamp

# Clean out _site and other caches. Requires the image to exist.
clean: image-build clean-coverage
	@echo "Cleaning Jekyll build artifacts..."
	@$(DOCKER_RUN) bundle exec jekyll clean

# Clean the coverage report directory.
clean-coverage:
	@echo "Cleaning coverage report..."
	@rm -rf _coverage

# Keep conversion caches by mode, but always discard _site and incremental
# metadata. The preparer fingerprints dependencies before reusing conversions.
# Each target runs it in its own recipe: make runs a shared prerequisite only
# once per invocation, so `make build serve` would not prepare serve's mode.
PREPARE_BUILD = $(DOCKER_RUN) ruby _bin/prepare_build.rb

# Build the site for production, rendering every page into a fresh _site.
build: image-build
	@$(PREPARE_BUILD) production
	@echo "Building site for production..."
	@docker run --rm $(DOCKER_RUN_OPTS) -v $(PWD):$(MOUNT) -w $(MOUNT) -e JEKYLL_ENV=production $(IMAGE) \
		bundle exec jekyll build --config _config.yml,.jekyll-cache/production.yml

.PHONY: golden
# Compare production output with `make golden BASE=<ref>`. Mount the git archive
# and working tree separately, each with a fresh cache and output directory.
# Set site.time once in a config overlay because the feeds and sidebar show it.
# Give archived PDFs their working-tree mtimes because jekyll-sitemap emits them
# as lastmod and git archive substitutes the commit time. Compare all output bytes.
# STANDARD_SITE=1 supplies _data/standard_site.json for a post and a book review.
# EDGES=1 overlays _bin/golden_edges/ and builds drafts, future, and unpublished content.
# Print missing, extra and changed paths to stdout. An empty diff exits zero.
# Build errors and differences fail the target. Remove the scratch trees on exit.
golden:
	@bash _bin/golden.sh "$(MAKE_COMMAND)"

# Profile separately so its configuration cannot displace another mode's cache.
serve-profile: image-build
	@$(PREPARE_BUILD) profile
	@echo "Profiling Jekyll build..."
	@echo "Output will be in '_site' and Liquid profiles in '_profile/'."
	@$(DOCKER_RUN) bundle exec jekyll build --profile --config _config.yml,.jekyll-cache/profile.yml

# Serves the site for local development, with live reloading.
# This target contains the solution to the '0.0.0.0' URL issue in browsers.
serve: image-build
	@$(PREPARE_BUILD) serve
	@echo "Serving site at http://localhost:$(PORT)..."
	@docker run --rm $(DOCKER_RUN_OPTS) -v $(PWD):$(MOUNT) -w $(MOUNT) -p $(PORT):4000 -p $(LIVERELOAD_PORT):$(LIVERELOAD_PORT) -e JEKYLL_ENV=docker $(IMAGE) \
		bundle exec jekyll serve --config _config.yml,_config_docker.yml,.jekyll-cache/serve.yml --watch --incremental --livereload --livereload-port $(LIVERELOAD_PORT)
#
# WHY THIS COMMAND IS STRUCTURED THIS WAY:
#
# We DO NOT set `--host 0.0.0.0` here on the command line. The reason is
# critical: the `--host` flag has the highest precedence and forces Jekyll to
# automatically set `site.url` to "http://0.0.0.0:4000", which completely
# ignores any `url` setting from our config files. Modern browsers block
# 0.0.0.0 for security, and so this would prevent local builds from rendering
# correctly.
#
# Instead, we delegate all configuration to the files loaded via `--config`.
# The `_config_docker.yml` file is responsible for two things:
#   1. `host: 0.0.0.0`: Makes the server accessible to Docker.
#   2. `url: ""`:       Generates browser-friendly relative links.
#
# The `-e JEKYLL_ENV=docker` flag helps ensure this file-based configuration is
# properly loaded and respected by the Jekyll `serve` command.

# Serve drafts with a separate conversion cache and a full initial render.
# Uses same logic to avoid 0.0.0.0 bug as serve
serve-drafts: image-build
	@$(PREPARE_BUILD) serve-drafts
	@echo "Serving site with drafts at http://localhost:$(PORT)..."
	@docker run --rm $(DOCKER_RUN_OPTS) -v $(PWD):$(MOUNT) -w $(MOUNT) -p $(PORT):4000 -p $(LIVERELOAD_PORT):$(LIVERELOAD_PORT) -e JEKYLL_ENV=docker $(IMAGE) \
		bundle exec jekyll serve --config _config.yml,_config_docker.yml,.jekyll-cache/serve-drafts.yml --drafts --future --watch --incremental --livereload --livereload-port $(LIVERELOAD_PORT)

# Interactive session within the image. Depends on image-build existing.
debug: image-build
	@echo "Starting interactive debug session in container..."
	@docker run -it $(DOCKER_RUN_OPTS) -p $(PORT):4000 -v $(PWD):$(MOUNT) -w $(MOUNT) $(IMAGE) /bin/bash

# List available scripts with one-line descriptions and invocations.
scripts:
	@uv run _scripts/list_scripts.py

# Rebuild the book ranking state, stage it for the browser, and open the ELO
# tool. Recorded match history is carried over by the extractor, so this is
# safe to run after every new review. Load the copy in $(DOWNLOADS) through the
# page's file input -- the tool has no auto-loading.
rank:
	@echo "Extracting book data..."
	@uv run _scripts/ranking/extract_book_data.py
	@mkdir -p "$(DOWNLOADS)"
	@cp $(RANKING_STATE) "$(DOWNLOADS)/"
	@echo "Copied state to $(DOWNLOADS)/book_ranking_state.json"
	@if [ -z "$(OPEN)" ]; then \
		echo "No xdg-open/open found. Open this manually:"; \
		echo "  file://$(PWD)/$(RANKING_TOOL)"; \
	else \
		echo "Opening $(RANKING_TOOL)..."; \
		$(OPEN) "file://$(PWD)/$(RANKING_TOOL)" >/dev/null 2>&1; \
	fi

# A run that selects no tests would pass without checking anything.
.PHONY: require-tests
require-tests:
	@if [ -z "$(strip $(TEST))" ]; then \
		echo "ERROR: No test files found. Check the TEST variable or your file structure." >&2; \
		exit 1; \
	fi

# Run Minitest tests located in _tests/ inside the Docker container.
test: require-tests image-build # Depends on the Docker image being built/up-to-date
	@echo "Running tests..."
	@# Echoing every discovered file buries the results on a full run.
	@# The list only helps when TEST was given explicitly, so print it then
	@# and print a count otherwise.
	@$(if $(filter command line,$(origin TEST)), \
		echo "Test files:" && echo "$(TEST)" | tr ' ' '\n', \
		echo "Found $(words $(TEST)) test files.")
	@echo "---"
	@$(DOCKER_RUN) bundle exec ruby -I _plugins -I _tests \
		-e "require 'test_helper'; ARGV.each { |f| load f }" \
		$(TEST)
	@echo "Tests finished successfully."

.PHONY: test-properties test-mutations test-mutations-scripts
test-properties: DOCKER_RUN_OPTS += -e COVERAGE_PARTIAL=1 -e PROPERTY_CASES="$(CASES)" -e PROPERTY_TARGET="$(TARGET)" $(if $(SEED),-e PROPERTY_SEED="$(SEED)") $(if $(STATS),-e PROPERTY_STATS="$(STATS)")
test-properties: image-build
	@case "$(PROFILE)" in quick|discovery) ;; *) echo "Use PROFILE=quick or PROFILE=discovery." >&2; exit 2;; esac
	@$(DOCKER_RUN) bundle exec ruby -I _tests _tests/support/property_test_suites.rb "$(TARGET)" $(if $(FILTER),--include "$(FILTER)")

test-mutations: DOCKER_RUN_OPTS += -e MUTATION_TEST_TARGET="$(TARGET)" -e PROPERTY_CASES="$(CASES)" -e MUTATION_TEST_TESTS="$(TESTS)" -e MUTATION_SEED="$(MUTATION_SEED)" $(if $(SEED),-e PROPERTY_SEED="$(SEED)")
test-mutations: check-mutation-options image-build
	@$(DOCKER_RUN) bundle exec ruby _tests/support/mutation_tests.rb

# Reject options that would make a mutation run unsafe or unrepeatable. Mutant
# kills a mutant when a test times out (MutationTimeout is 5 s), so the run
# must use the quick profile; discovery's 1,000 cases could time out and
# score a false kill. A CASES override would change the generated inputs
# between runs, so every run uses the same profile's case count.
.PHONY: check-mutation-options
check-mutation-options:
	@case "$(PROFILE)" in quick) ;; *) echo "make test-mutations requires PROFILE=quick (got PROFILE=$(PROFILE)). Discovery runs can time out under Mutant's 5 s limit and count as kills." >&2; exit 2;; esac
	@if [ "$(origin CASES)" != "file" ]; then echo "make test-mutations does not accept CASES (got CASES=$(CASES)). Every mutation run uses the default 100 cases." >&2; exit 2; fi
	@case "$(TESTS)" in all|examples) ;; *) echo "Use TESTS=all or TESTS=examples (got TESTS=$(TESTS))." >&2; exit 2;; esac

# Run Python tests for repository scripts and skill-local generators.
test-scripts:
	@echo "Running script tests..."
	@uv run --project _scripts pytest _scripts/tests/ .agents/skills/parse-book-notes/tests/ -v
	@echo "Script tests finished."

# Mutation-test the AT Protocol publisher (atproto/publish.py) with mutmut.
# MUTANTS='<glob>' narrows the run by mutant name, for example
# MUTANTS='atproto.publish.x_sync_documents*'. The two symlinks let publish.py
# (parent^3 -> _scripts/_config.yml) and the workflow test (parents[2] ->
# _scripts/.github) resolve repo files from the mutants/ copy. mutants/ is
# removed first: mutmut keeps a mutant's old result while its function's
# source is unchanged, even after the tests change, so the disposition gate
# would otherwise judge stale results.
test-mutations-scripts:
	@rm -rf _scripts/mutants
	@[ -L _scripts/_config.yml ] || ln -s ../_config.yml _scripts/_config.yml
	@[ -L _scripts/.github ] || ln -s ../.github _scripts/.github
	@cd _scripts && ATPROTO_HYPOTHESIS_PROFILE=quick uv run mutmut run $(if $(MUTANTS),'$(MUTANTS)') || exit $$?; \
		uv run mutmut results --all true | uv run python ci/check_mutation_dispositions.py \
			--meta mutants/atproto/publish.py.meta --dispositions tests/mutation_dispositions.yml

.PHONY: raise-sites
raise-sites: image-build
	@$(DOCKER_RUN) bundle exec ruby _tests/support/raise_sites.rb

# Run tests and generate a code coverage report.
test-cov: DOCKER_RUN_OPTS += $(if $(RAISE_EVENTS_FILE),-e RAISE_EVENTS_FILE="$(RAISE_EVENTS_FILE)")
test-cov: require-tests image-build clean-coverage
	@echo "Running tests and generating coverage report..."
	@# The test command is the same as 'test', but SimpleCov (enabled in test_helper)
	@# will automatically generate the report in the '_coverage/' directory.
	@$(DOCKER_RUN) bundle exec ruby -I _plugins -I _tests \
		-e "require 'test_helper'; ARGV.each { |f| load f }" \
		$(TEST)
	@echo "---"
	@echo "Coverage report generated in '_coverage/index.html'."
	@echo "To view on macOS, run: open _coverage/index.html"
	@echo "To view on Linux, run: xdg-open _coverage/index.html"

# Run coverage and generate a machine-readable summary for LLM agents.
test-summary: require-tests image-build clean-coverage
	@echo "Running tests and generating coverage report..."
	@# First, run the tests once with coverage enabled to generate
	@# _coverage/coverage.json. The Minitest output stays visible because it
	@# is the only place a failing test is reported.
	@$(DOCKER_RUN) bundle exec ruby -I _plugins -I _tests \
		-e "require 'test_helper'; ARGV.each { |f| load f }" \
		$(TEST)
	@echo "---"
	@echo "Generating machine-readable coverage summary..."
	@# Then, run the Rake task to parse the JSON and create the summary file.
	@$(DOCKER_RUN) bundle exec rake coverage:summary
	@echo "---"
	@echo "Displaying summary from _coverage/coverage_summary.txt:"
	@cat _coverage/coverage_summary.txt

# Run RuboCop linter.
lint: image-build
	@echo "Running linter..."
	@$(DOCKER_RUN) bundle exec rubocop

# Run Ruff (lint + format check) on all Python scripts.
# Runs from _scripts/ so its pyproject.toml supplies the config and the
# relative excludes resolve against the repo root.
lint-scripts:
	@echo "Running Ruff on Python scripts..."
	@cd _scripts && uv run ruff check ..
	@cd _scripts && uv run ruff format --check ..

# Apply Ruff formatting and safe fixes to all Python scripts.
format-scripts:
	@echo "Formatting Python scripts with Ruff..."
	@cd _scripts && uv run ruff format ..
	@cd _scripts && uv run ruff check --fix ..

# Build the site and check for broken links/HTML issues.
check-links: build
	@echo "Checking generated site for broken links and HTML issues..."
	@$(DOCKER_RUN) bundle exec ruby _bin/check_links.rb

# Build the site and check that Jekyll rendered every page: HTML exists,
# starts with a doctype, and contains no leaked front matter.
check-html: build
	@echo "Checking the structure of generated HTML files..."
	@$(DOCKER_RUN) bundle exec ruby _bin/check_html_structure.rb

# Build the site and check that each feed is valid Atom XML with entries.
check-feeds: build
	@echo "Checking generated feeds..."
	@$(DOCKER_RUN) bundle exec ruby _bin/check_feeds.rb

# Check markdown reference links: undefined [text][id], duplicate [id]:,
# and orphaned [id]: definitions. All three fail the build.
check-refs: image-build
	@echo "Checking all documents for reference link problems..."
	@$(DOCKER_RUN) bundle exec ruby _bin/check_reference_links.rb

# Check all documents for strict Liquid compliance.
check-liquid: image-build
	@echo "Checking all documents for strict Liquid compliance..."
	@$(DOCKER_RUN) bundle exec ruby _bin/check_strict.rb

# Measure every image slot in headless Chromium at each CSS breakpoint and
# at 1x/2x/3x density. Fails when a srcset image's `sizes` or candidate
# widths do not fit its slot; prints each slot's width range. Runs on the
# host through uv, not in Docker: the Jekyll image has no browser.
check-images: build
	@echo "Measuring image slots in headless Chromium..."
	@cd _scripts && uv run --group browser playwright install --only-shell chromium
	@cd _scripts && uv run --group browser python ci/check_image_sizes.py ../_site

# Load every styled page in headless Chromium with the light and then the
# dark color scheme. Fails when a probed color (text, links, code, cards,
# rules) does not change between schemes, or the page background is not
# white / theme_color_dark: catches a lost or overridden `color-scheme`,
# which the light-dark() tokens depend on. Runs on the host through uv.
check-colors: build
	@echo "Checking light and dark color schemes in headless Chromium..."
	@cd _scripts && uv run --group browser playwright install --only-shell chromium
	@cd _scripts && uv run --group browser python ci/check_color_scheme.py ../_site

# Query YARD for code objects carrying a doc tag (default: any custom tag
# declared in .yardopts — derived from it directly so a new --tag entry
# doesn't need a matching Makefile edit).
# --no-cache reparses the source each run (plain `yard list` passes -c and
# reads a stale .yardoc registry); -q hides parse warnings from test stubs.
#   make doc-index
#   make doc-index QUERY='has_tag?(:gotcha)'
CUSTOM_TAG_QUERY := $(shell grep '^--tag ' .yardopts | sed -E 's/^--tag ([a-zA-Z_]+):.*/has_tag?(:\1)/' | paste -sd '|' - | sed 's/|/ || /g')
QUERY ?= $(CUSTOM_TAG_QUERY)
doc-index: image-build
	@$(DOCKER_RUN) bundle exec yard list --no-cache -q --query '$(QUERY)'

# Print the full YARD docstring for one code object, including custom tags.
# Not `yard display`: it reads the cached .yardoc registry, ignores .yardopts
# (so it omits @gotcha, @validator, etc.), and writes an HTML page to doc/,
# which Jekyll then copies into _site/ and html-proofer fails on. Running
# Yardoc first in the same process reparses the source and registers the tags.
#   make doc-show OBJ=Jekyll::Books::Core::BookLinkResolver
#   make doc-show OBJ='Jekyll::Books::Core::BookLinkResolver#resolve'
doc-show: image-build
	@$(DOCKER_RUN) bundle exec ruby -ryard -e \
		'YARD::CLI::Yardoc.run("--no-cache", "--no-output", "--no-stats", "-q"); object = YARD::Registry.at(ARGV[0]) or abort("No YARD object: #{ARGV[0]}"); puts object.format(format: :text)' \
		'$(OBJ)'

# Install the custom pre-commit hook that runs formatters inside Docker.
# This target must be run on the HOST machine. Git names the directory: in a
# linked worktree .git is a file, and the hooks belong to the main checkout.
hooks-install: image-build prettier-image-build _bin/pre-commit.sh
	@echo "Installing custom Docker-based pre-commit hook..."
	@hooks=$$(git rev-parse --git-path hooks) && \
		mkdir -p "$$hooks" && \
		cp _bin/pre-commit.sh "$$hooks/pre-commit" && \
		chmod +x "$$hooks/pre-commit" && \
		echo "Pre-commit hook installed at $$hooks/pre-commit."
	@echo "It will run RuboCop on staged .rb files, Prettier on staged .md files,"
	@echo "and Ruff on staged .py files."

# Run RuboCop --autocorrect on all Ruby files to establish a clean formatting baseline.
# This target modifies files on the host via the volume mount.
lint-fix: image-build
	@echo "Running RuboCop --autocorrect on ALL Ruby files to establish a clean baseline..."
	@# Run RuboCop, ignore its non-zero exit code (1 or 123) with '|| true' to prevent 'make' from failing.
	@$(DOCKER_RUN) bundle exec rubocop --autocorrect --format quiet > /dev/null 2>&1 || true
	@echo "All Ruby files have been safely auto-corrected. Please review and commit changes."

# Build the Prettier Docker image. Uses a stamp file so the build only runs
# when Dockerfile or config files actually change.
.prettier-image.stamp: Dockerfile.prettier .prettierrc .prettierignore
	@echo "Building Prettier image $(PRETTIER_IMAGE)..."
	@docker build -f Dockerfile.prettier -t $(PRETTIER_IMAGE) .
	@touch .prettier-image.stamp

# Rebuild when the stamp outlived the image, as image-build does.
prettier-image-build: .prettier-image.stamp
	@docker image inspect $(PRETTIER_IMAGE) >/dev/null 2>&1 || { \
		rm -f .prettier-image.stamp; \
		$(MAKE) --no-print-directory .prettier-image.stamp; \
	}

# Rebuild without cache.
prettier-image-rebuild: Dockerfile.prettier .prettierrc .prettierignore
	@echo "Rebuilding Prettier image $(PRETTIER_IMAGE) with --no-cache..."
	@docker build --no-cache -f Dockerfile.prettier -t $(PRETTIER_IMAGE) .
	@touch .prettier-image.stamp

# Run Prettier on ALL Markdown files (respects .prettierignore).
format-md: prettier-image-build
	@echo "Running Prettier on all Markdown files..."
	@docker run --rm $(DOCKER_RUN_OPTS) -v $(PWD):$(MOUNT) -w $(MOUNT) $(PRETTIER_IMAGE) \
		prettier --write "**/*.md"
	@echo "All Markdown files formatted. Please review and commit changes."

# Run Prettier on specific files: make prettier file.md _books/*.md
PRETTIER_FILES := $(filter-out prettier,$(MAKECMDGOALS))
prettier: prettier-image-build
	@if [ -z "$(PRETTIER_FILES)" ]; then \
		echo "Error: No files specified."; \
		echo "Usage: make prettier <file1.md> <file2.md>"; \
		exit 1; \
	fi
	@docker run --rm $(DOCKER_RUN_OPTS) -v $(PWD):$(MOUNT) -w $(MOUNT) $(PRETTIER_IMAGE) \
		prettier --write $(PRETTIER_FILES)

# --- Tier 4: Backward Compatibility Aliases ---
# These aliases maintain backward compatibility for muscle memory.
# All aliases point to the new hybrid-named targets.

image: image-build
refresh: image-rebuild
lock: deps-lock
coverage: test-cov
coverage-summary: test-summary
drafts: serve-drafts
profile: serve-profile
check: check-links
check-strict: check-liquid
install-hook: hooks-install
format-all: lint-fix

# File arguments belong to the phony formatting action, not Make's file
# freshness checks. Give them explicit no-op recipes to suppress status noise.
ifneq ($(filter prettier,$(MAKECMDGOALS)),)
ifneq ($(strip $(PRETTIER_FILES)),)
.PHONY: $(PRETTIER_FILES)
$(PRETTIER_FILES):
	@:
endif
endif
