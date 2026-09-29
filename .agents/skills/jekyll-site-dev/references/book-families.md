# Book Families & `canonical_url`

When a book is re-reviewed, the old review moves to a subdirectory and a new
canonical review takes its place:

```
_books/hyperion.md                      ← canonical (NO canonical_url)
_books/hyperion/review-2023-10-17.md    ← archived  (canonical_url: /books/hyperion/)
```

## Rules

- The **canonical review** (top-level file) must **never** have `canonical_url`
  in its front matter. It _is_ the canonical page.
- **Archived reviews** set `canonical_url` to the canonical page's URL so the
  link resolver filters them out and `book_link` always points to the current
  review.
- When adding metadata (ISBN, Wikidata, etc.) to book families, do **not**
  copy `canonical_url` from an archived review into the canonical file.

`BookFamilyValidator` breaks the build if a page referenced as a canonical
target also has `canonical_url` set (see **Build Validators**).
The link resolver filters archived reviews by rejecting entries with a
local `canonical_url`.

## JSON-LD metadata for shared Book IDs

`BookIdentityResolver` gives every review in a local family the canonical
review URL as its Book `@id`. Each review still supplies its own Book metadata,
so `BookMetadataConsistencyValidator` checks published family members during
the link-cache build and stops the build when explicit ISBN, language,
publication-date, work QID, or Wikidata edition identity values conflict.

- ISBN punctuation is ignored, ISBN-10 and its equivalent `978` ISBN-13 are
  treated as the same identifier, and distinct ISBNs fail validation.
- An omitted language emits `en`, so it conflicts with an explicit language
  other than English.
- Publication dates may use different precision (`1989` and `1989-06` are
  compatible). Shared year, month, or day components must agree.
- Missing ISBN or publication-date values are allowed. A review with less
  metadata is incomplete, but does not contradict a value on another review.
- Distinct `wikidata_qid` values for members of one review family conflict
  because those reviews share a Book ID.
- `same_as_urls` lists may contain different subsets of valid links. Different
  explicit Wikidata entity QIDs conflict; other differing links require manual
  review because a subset can still identify the same entity. Review every
  link for edition accuracy when editing book metadata.

Unrelated books without a local `canonical_url` relationship keep independent
Book IDs and are not compared.
