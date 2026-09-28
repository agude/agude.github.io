---
name: stub-book
description: >-
  Creates a new book-review stub in _books/ with standard front matter, Liquid
  captures, Wikidata metadata, and supporting author or series pages. Use when
  adding a new book review, including requests to create a book-review file.
---

# Stub Book

Create a canonical book-review stub in `_books/`. Run the commands below from
the project root.

This workflow does not cover re-reviews. For a review whose book already has a
canonical page, follow the book-family and `canonical_url` workflow in
`../jekyll-site-dev/references/book-families.md` instead.

Use `/stub-book <title>`. The request may also include the author, series,
book number, or a Wikidata QID. Look up any missing detail before creating the
file.

## Gather the book details

Confirm the title and author before creating the file. Also determine whether
the work belongs to a series, its number in that series, and whether it is an
anthology or short-story collection.

For a series that already appears on the site, use an existing `_books/` entry
to match the stored author name, series name, and numbering. The stub script
refuses to overwrite an existing output path; treat that error as a path or
duplicate-book conflict and resolve it before continuing.

The stub script creates a single-author novel. For multiple authors, an
anthology, or another atypical work, use its output only as a starting point:

- Change `book_authors` to a YAML list when applicable.
- Set `is_anthology: true` for an anthology or short-story collection. The
  short-story link cache scans only books with this exact value.
- Replace the generated opening and captures with forms appropriate to the
  contributors. The standard template assumes one author.

The stub script quotes and escapes YAML-sensitive title, author, series, and
QID values. Pass their literal values on the command line; do not add YAML
escaping yourself.

## Resolve the Wikidata work

Use `wikidata_qid` as a work/research QID when one exists. It identifies the
literary work and can supply work-level awards. It does not identify the
edition being reviewed and must not supply the Book's ISBN, publication date,
or `same_as_urls`.

```bash
(cd _scripts/metadata && uv run fetch_book_metadata.py "Book Title")
```

The script lists candidates on stderr and never selects one, even when the
search returns exactly one result. Inspect the candidates and select the
correct work explicitly:

```bash
(cd _scripts/metadata && uv run fetch_book_metadata.py Q_WORK_ID)
```

Use that work QID with the stub command below. If no candidate is correct, do
not select a fallback; continue without a QID and report that the metadata
still needs manual entry.

To add edition metadata, identify the exact edition/version represented by
the review and verify its Wikidata entity manually. Entity type alone is not
enough to establish that it represents the reviewed version. If no exact
entity can be verified, omit edition metadata; do not borrow an ISBN, date, or
links from the work or an arbitrary translation.

Use the metadata scripts rather than an ad hoc Wikidata request. They include
the required `User-Agent`; raw `requests` or `urllib` calls can receive a 403.

## Create the stub

Run the script with the known details. Omit `--series` for a standalone work,
and omit `--qid` only when no reliable work QID is available.

```bash
uv run _scripts/skills/stub_book.py \
    --title "The Honor of the Queen" \
    --author "David Weber" \
    --series "Honor Harrington" \
    --book-number 2 \
    --qid Q3400447
```

The script writes `_books/<snake_case_title>.md` by default. Use
`--output _books/<filename>.md` or `-o _books/<filename>.md` only after
confirming that the path is new.
`--title` and `--author` are required; `--book-number` defaults to `1`.
It generates:

- today’s `date`, the title, author, series, book number, `rating: null`,
  `is_anthology: false`, and the expected cover-image path;
- `wikidata_qid` when `--qid` is supplied;
- a first paragraph that uses the book, author, and series Liquid tags; and
- the standard capture blocks after that paragraph, including `this_series`
  only for a series work.

The opening paragraph is the excerpt. Keep capture blocks below it.

## Enrich the front matter

When the file has a reliable QID, populate its metadata:

```bash
(cd _scripts/metadata && uv run update_book_metadata.py \
    _books/the_honor_of_the_queen.md)
```

By default, the updater only adds missing values. With the work QID in
front matter, it can populate `awards`; it will not infer edition metadata
from that QID. Pass `--edition-qid` only after verifying the reviewed edition
entity. The updater then reads `isbn`, `date_published`, and `same_as_urls`
from that entity. Automatic `same_as_urls` output is limited to the verified
Wikidata entity and its sitelink; add other edition-specific catalog links
only after checking them manually. Do not use `--force` unless replacing a
manually curated value is intentional. Use `--only` to refresh a specific
field.

Review the result before treating it as final:

- Refine a year-only `date_published` value to `YYYY-MM` or `YYYY-MM-DD` when a
  reliable source supports a more precise date for the reviewed edition.
- The updater never searches related editions for an ISBN. To inspect
  candidates, run:

  ```bash
  (cd _scripts/metadata && uv run list_editions.py Q_WORK_ID)
  ```

  After verifying the reviewed version, pass its QID explicitly:

  ```bash
  (cd _scripts/metadata && uv run update_book_metadata.py \
      _books/the_honor_of_the_queen.md --edition-qid Q_EDITION_ID)
  ```

- For an anthology, inspect awards for the individual stories as well as the
  collection. The updater only looks up awards attached to the book’s QID;
  add verified Hugo, Nebula, or Locus awards for its contents to `awards`.
- Verify that each `same_as_urls` value identifies the reviewed edition or
  version. Omit work-level links, including catalog links that identify only
  the literary work.

## Create supporting pages

Generate missing author and series page stubs after the new book is in `_books/`:

```bash
uv run _scripts/content/make_pages.py
```

For each new author page, fetch the person’s metadata:

```bash
(cd _scripts/metadata && uv run fetch_author_same_as.py "Author Name")
```

Select the person rather than a bibliography or disambiguation item. Copy the
returned `pen_names` and `same_as_urls` into the author page under
`books/authors/`. Preserve values already curated on an existing author page.

## Validate and report

Run `make check-liquid` after the stub and supporting pages are complete. It
renders the generated Liquid without requiring a finished review. Before
publishing the completed review and cover image, run all content gates:

```bash
make check-links && make check-refs && make check-liquid
```

Report the file and supporting pages created, the QID and metadata added, and
the remaining work: cover image at the `image` path, final rating and review
date, any manual metadata corrections, and any validation failure.
