# AGENTS.md

`GEMINI.md` is a symlink to this file.

## Context

Jekyll-based static site (alexgude.com) running in Docker.
**Crucial:** Always use `just` recipes. Never run `jekyll` or `bundle` directly.

## Operations

Run `just` to list the recipes. A recipe's comment says what it does, and the
header of the script it runs holds the details and options. The host needs
Docker, `uv`, and `just` (`brew install just`); `just sync` installs the rest.
Ruby runs in Docker through `_bin/run_ruby.sh`. CI runs the same recipes with
`RUBY_MODE=native`.

These rules are not in the recipe list:

- **Before merging,** run `just check`. See [Content checks](#content-checks).
- **Focused tests:** pass files to `just test-ruby` or `just test-python`.
- **Second preview:** `just serve --port 4001 --livereload-port 35730`. A
  signal sent only to the `just` process can leave the container running; stop
  it with `docker stop`.
- **Formatting:** `just format` with no arguments formats all Ruby and Python.
  Name Markdown files to format them, and use their `.agents/skills/` paths, not
  `.claude/skills/`, which is a symlink. Use the `.agents/skills/` paths for
  `git add` and `git diff` too.
  The pre-commit hook skips dot paths, including `.agents/`, because Prettier
  pads compact tables and escapes unprotected kramdown abbreviation
  definitions. Keep this exclusion. After formatting skill Markdown, inspect
  the diff for Liquid tags, fenced examples, abbreviations, and tables. Put
  `<!-- prettier-ignore -->` immediately before abbreviation definitions and
  tables that must stay compact.
- **Dependencies:** `just lock` resolves a changed `Gemfile` or
  `pyproject.toml` and keeps other versions. `just update-gems` updates every
  gem.
- **Hook:** run `just hooks-install` again after changing `_bin/pre-commit.sh`.
  The installed hook is a copy.
- **Property failures:** a failing property prints the `just test-properties`
  command that replays it. A seed stops reproducing the failure once its
  generator changes, so keep each confirmed shrunken input as a literal
  regression test. `check_property` in `_tests/support/property_test.rb`
  documents interaction statistics. For the publisher's Hypothesis tests, set
  `ATPROTO_HYPOTHESIS_PROFILE=discovery` to run 1,000 examples.
- **Mutation survivors:** triage each survivor in
  `_tests/support/mutation_dispositions.yml` (Ruby) or
  `_scripts/tests/mutation_dispositions.yml` (the publisher). Their headers
  explain the entries and what fails a run.
- **Refactors:** `just golden <ref>` must show no difference from `<ref>` when
  the published site should not change. When the output differs, it prints the
  path of a word diff under `/tmp`.
- **Expected build warnings:** `RENDER_AUTHOR_LINK_FAILURE` ("Nonexistent
  Author") and the undefined unit `XYZ` come from `test.md`, which exercises
  failure paths on purpose.
- **Code docs:** read the tagged docs for a class (`just doc-index`,
  `just doc-show`) before changing it.

### Content checks

`just check` runs the source checks, builds the site once, and runs every check
on that build. It needs no credentials and publishes nothing.

`_bin/check_built.sh` defines the built-site checks, and its header describes
each one. All of them run even if one fails, and the last line names the
failures. `just check-built` runs them on an existing build; name a check, such
as `just check-built html`, to run it alone. Run `just check-images` after
changing image CSS, layouts, or `image_derivatives`, and `just check-colors`
after changing colors or `color-scheme`.

Run `just rehearse-publish` after changing a layout, the publisher, or the
deploy workflow. On `main`, CI publishes AT Protocol records and then rebuilds,
and `_scripts/diagnostics/compare_publication_builds.py` stops the deploy if
the rebuild changed anything but the document links. By then the records are
public. The rehearsal runs that part locally with a fixture map and no
credentials.

No check replaces another: the header of `_bin/check_reference_links.rb`
explains what the rendered-site checks cannot see.

Any recipe that builds replaces `_site`. A running `just serve` then serves the
production build, with production URLs, until it regenerates. Run production
checks in a separate worktree while a preview is running.

## Architecture Map

- **Content:** `_posts/` (Blog), `_books/` (Reviews collection).
- **Layouts:** `_layouts/`, `_includes/`.
- **Plugins:** `_plugins/src/` (Domain-Driven Design).
  - `infrastructure/`: Low-level utils (Logger, Text, URL), **Link Cache**,
    `GeneratedStaticFile`, `MarkdownWhitespaceNormalizer`,
    `MarkdownLinkFormatter`. Post-render hooks that rewrite tags share
    `HtmlScan` (start-tag tokenizer that skips comments and raw text) and
    `HtmlAttributes` (read, add, or remove attributes); image checks share
    `LocalImage` (what counts as a local image and which file it names).
  - `ui/`: Generic components (Cards, Ratings, Citations,
    `MarkdownCardUtils`).
  - `seo/`: Three subsystems all read by (or emitting for) `_includes/head.html`:
    - `JsonLdInjector` populates `site.data['generated_json_ld_scripts']`
      with `<script type="application/ld+json">` tags. Layout-keyed
      dispatch via `LAYOUT_GENERATORS`; unknown layout raises.
    - `SeoMetaInjector` populates `site.data['seo_meta']` with meta tag
      values (title, og_*, twitter_*, description, canonical, robots).
      Layout knowledge limited to title suffixes (`LAYOUT_TITLE_SUFFIX`),
      article classification (`ARTICLE_LAYOUTS`), and indexing
      (`NOINDEX_LAYOUTS`, `NO_CANONICAL_LAYOUTS`). The cross-check test
      `test_every_known_layout_has_article_classification` enforces that
      every layout in `LAYOUT_GENERATORS` is explicitly classified.
    - `StandardSiteWellKnownGenerator` emits
      `.well-known/site.standard.publication` for AT Protocol / Bluesky
      verification; head.html renders the matching link tags from
      `standard_site.publication_uri` (config) and
      `_data/standard_site.json` (CI-generated). See the skill reference
      `atproto-standard-site.md`.
  - `content/`: Domain logic (Books, Posts, Authors, Series, **Markdown Output**).
- **AT Protocol publish:** `_scripts/src/blog/atproto/` syncs posts and book
  reviews to `site.standard.document` records in CI (main only); the PDS is
  the state store. `just blog publish` has only the commands that cannot
  write. `python -m blog.atproto._admin` has the rest, and no recipe may run
  it. Operational runbook:
  `.claude/skills/jekyll-site-dev/references/atproto-standard-site.md`.
- **Python tools:** `_scripts/` is a uv project with one package, `blog`, in
  `_scripts/src/blog/`. `just blog --help` lists its commands. The tools are
  moving into it one family at a time; recipes and CI run the rest. Import from
  the module that owns a function, such as
  `from blog.front_matter import split_front_matter`.
- **Tests:** `_tests/` (Mirrors `_plugins/src/` structure).

## Git Conventions

- **`book-*` branches are active.** They mark books the owner is currently
  reading; never delete them during housekeeping.
- **Do not merge a branch straight into `main`.** CI runs the content checks
  on push to any branch, and on `main` the same run deploys the site once they
  pass. A direct `git merge` and push makes `main` the first place the merged
  result is checked: a failure leaves `main` broken, with no deploy, until a
  fix lands. A malformed reference-link definition reached production through
  a direct merge: two `[id]:` definitions got joined onto one line during a
  prose rewrap, kramdown swallowed the second, and the live page rendered a
  bare Wikipedia URL in the middle of a paragraph. Before merging, either push
  the branch and let its CI run pass (a PR shows that run), or run
  `just check` locally.

## Development Rules

1.  **Separation of Concerns:**
    - **Tags** (`tags/`) are thin wrappers; check `render_mode` and delegate.
    - **Utils** (`[domain]/[util].rb`) orchestrate logic.
    - **Finders** fetch data; **Renderers** generate HTML.
2.  **Error Handling:** Use `PluginLoggerUtils.log_liquid_failure`.
3.  **Testing:** Create a matching test file in `_tests/` for every new class.
    A class covered only by a subsystem-level test names that test in a
    comment line, `# Tested by: _tests/<path>.rb`, which the plugin navigator
    reads.
4.  **Link Cache:** The site relies on `site.data['link_cache']` (built by
    `LinkCacheGenerator`) for O(1) lookups of books/authors.
5.  **Break, don't fail silently.** When an invariant is violated, raise
    `Jekyll::Errors::FatalException` to stop the build. A broken build is
    always better than silently wrong output — wrong output ships to
    production and is discovered much later.
6.  **Documentation:** Document plugin behavior, architecture, pipelines, and
    gotchas in YARD tags (`@pattern`, `@gotcha`, `@validator`, `@pipeline`) on
    the code. `.agents/skills/**/references/` holds only author-facing material
    (writing, style, Liquid syntax for authors, and operational runbooks). Never
    add implementation documentation there.
