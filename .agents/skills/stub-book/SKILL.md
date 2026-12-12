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
book number, or a Wikidata QID. Research what is missing, create everything
with one command, and then review the result.

## Research the book

Decide each of these yourself. The command checks them against the site, but it
cannot tell whether you chose the right work or person.

- **Title and author.** Confirm both. Use the author name that the site already
  uses: see `books/authors/`, whose pages also list `pen_names`.
- **Series and number.** For a series that the site has, copy the spelling from
  `books/series/`, and the numbering from its reviews.
- **The work's QID.** Use the original literary work. An edition or a
  translation normally has less metadata, and is often the first result.
- **The author's QID**, if the author has no page. Choose the person, not a
  bibliography, an award, or a disambiguation item.

Search for the QIDs. Neither command ever selects a candidate, even when there
is only one:

```bash
just blog book metadata "Book Title"
just blog author metadata "Author Name"
```

Run the same command with a QID to see what it holds, and check that it is the
right item. If no item is correct, do not use a similar one, and do not create
the review: report that the work or the author needs a Wikidata item. The build
fails without either QID.

Use these commands rather than an ad hoc Wikidata request. They include
the required `User-Agent`; raw `requests` or `urllib` calls can receive a 403.

## Create the review

```bash
just blog book new \
    --title "The Fifth Season" \
    --author "N. K. Jemisin" \
    --author-qid Q2427544 \
    --series "The Broken Earth" \
    --book-number 1 \
    --qid Q25217632
```

Leave out `--author-qid` if the author has a page, and `--series` for a
standalone work. `--book-number` defaults to `1`. Pass the literal names: the
command quotes them for YAML.

It creates `_books/<snake_case_title>.md`, with Wikidata metadata, the opening
sentence, and the standard captures. It also creates the author and series pages
that are missing, and leaves existing ones alone. The opening paragraph is the
excerpt; keep the captures below it.

If something conflicts with the site, such as a work that already has a review
or another spelling of a name, or if a lookup fails, it creates nothing and says
why. Resolve the conflict; do not work around it with `--output`. If it stops
while writing, it names the files that it created. Delete those before another
try.

### Anthologies and multiple authors

The command writes a novel by one author. For another kind of book, name one
author, and then finish the review by hand:

- Change `book_authors` to a YAML list. Run `just blog content pages` to create
  the pages of the other authors. It leaves their metadata blank, and the build
  fails until you copy `wikidata_qid`, `pen_names`, and `same_as_urls` from
  `just blog author metadata Q_PERSON_ID`.
- Set `is_anthology: true` for an anthology or short-story collection. The
  short-story link cache scans only books with this exact value.
- Rewrite the opening and the captures, which assume one author and a novel.
- Look up awards for the individual stories. The command finds only those of the
  book's own QID. Add verified Hugo, Nebula, or Locus awards to `awards`.

## Review the metadata

- Refine a year-only `date_published` value to `YYYY-MM` or `YYYY-MM-DD` when
  Goodreads, a publisher, or another reliable source supports a more precise
  date.
- Check that the ISBN is of the intended edition, and prefer a 13-digit one
  (`978-...`). The command uses the work's own ISBN, then the first English
  edition's, then any edition's. To see the choices, run
  `just blog book editions Q_WORK_ID`.
- If `same_as_urls` has few links, check that the QID is the work's and not an
  edition's.
- Check that an author's `pen_names` are names the site should link to them.
- Do not add the Wikidata URL to `same_as_urls`. The build generates it from
  `wikidata_qid` and fails if `same_as_urls` lists one.

To fetch one field again, use `just blog book update _books/<file>.md --only
isbn`. Do not use `--force` unless replacing curated values is intentional.

## Validate and report

Add the cover image at the `image` path, and then run `just check-liquid`. It
renders an unfinished review, but fails if the cover is missing. Without a cover
yet, that must be its only complaint about the new files. Before publishing the
completed review, run `just check`.

Report the files created, the QIDs and metadata added, and the remaining work:
the cover image, the final rating and review date, any manual metadata
corrections, and any validation failure.
