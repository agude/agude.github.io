# Book Review Structure

Use this reference when editing or reviewing book reviews on alexgude.com.

## Contents

- [File Location](#file-location)
- [Front Matter](#front-matter)
- [First Paragraph](#first-paragraph)
- [Capture Blocks](#capture-blocks)
- [Paragraph 2 Transition](#paragraph-2-transition)
- [Paragraph Structure](#paragraph-structure)
- [One Spine Per Review](#one-spine-per-review)
- [Reviewing a Sequel](#reviewing-a-sequel)
- [Cutting a Section](#cutting-a-section)
- [Common Sections](#common-sections)
- [Literary Comparisons](#literary-comparisons)
- [Backlinks](#backlinks)
- [Ending Pattern](#ending-pattern)

## File Location

Store book reviews as Markdown files in `_books/`.

## Front Matter

```yaml
---
date: 2025-01-19
title: Book Title
book_authors: Author Name
series: Series Name  # or null
book_number: 1
rating: 4
image: /books/covers/book_title.jpg
wikidata_qid: Q12345  # required; the build fails without it
awards:
  - hugo
  - nebula
---
```

For multiple authors:
```yaml
book_authors:
  - First Author
  - Second Author
```

## First Paragraph

Treat the first paragraph as a standalone lede with the following constraints:

1. **Pulled out for previews**: The site uses it in social media cards, the front page, and related-book sections.
2. **No capture variables**: Do not define `{% capture %}` blocks in this paragraph. A capture becomes the excerpt instead of the paragraph text. Inline plugin tags (`{% book_link %}`, `{% author_link %}`, `{% series_text %}`) work fine.
3. **Can use page variables**: `{{ page.title }}`, `{{ page.book_authors }}`, and `{{ page.series }}` are available.
4. **Must stand alone**: Write it so it makes sense without the rest of the review. Keep the premise concise.
5. **No quality verdict**: Give the plot premise (new situation, conflict, who's involved), not how good it is --- the verdict belongs in paragraph 2. Before drafting P1 options, read the existing P2 so P1 doesn't preempt it (the constraint runs both ways).

Standard opening pattern:
```markdown
{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is [description]. It follows [brief plot/premise].
```

For series:
```markdown
{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is the [Nth] book in {% series_text page.series link=false %}. It [continues/follows]...
```

For multiple authors:
```markdown
<cite class="book-title">{{ page.title }}</cite>, by <span
class="author-name">{{ page.book_authors[0] }}</span> and <span
class="author-name">{{ page.book_authors[1] }}</span>, is ...
```

For siblings (like the Strugatsky brothers):
```markdown
<cite class="book-title">{{ page.title }}</cite>, by brothers <span
class="author-name">{{ page.book_authors[0] | split: " " | first }}</span> and
<span class="author-name">{{ page.book_authors[1] }}</span>, is ...
```

For 3+ authors (anthologies), do not enumerate all authors in the first paragraph. Describe the work generically:
```markdown
<cite class="book-title">{{ page.title }}</cite> is the twelfth book in
{% series_text page.series link=false %}. It's an anthology
of Bolo stories written by three different authors.
```

## Capture Blocks

Immediately after the first paragraph, define reusable template variables:

```liquid
{% capture this_book %}{% book_link page.title %}{% endcapture %}
{% capture the_author %}{% author_link page.book_authors link=false %}{% endcapture %}

{% capture other_book %}{% book_link "Other Book Title" %}{% endcapture %}
{% capture authors_lastname %}{% author_link "Full Name" link_text="Lastname" possessive %}{% endcapture %}
```

Naming conventions:
- `this_book` --- the book being reviewed
- `the_author` or `the_authors_lastname` --- the author
- Book titles as snake_case: `look_to_windward`, `the_player_of_games`
- Author possessives: `bankss`, `simmonss` (add 's even after s)
- Author lastname: `banks_lastname`, `simmons_lastname`
- Author lastname possessive: `bankss_lastname`

These names come from the template in `_books/_template/*.md`.

When you suggest captures for an author, give all four forms: full name, full-name possessive, last name, and last-name possessive. An unused capture does no harm; a missing one interrupts drafting. The `parse-book-notes` skill's scripts generate the full set.

```liquid
{% capture fall %}{% author_link "Isabel Fall" %}{% endcapture %}
{% capture falls %}{% author_link "Isabel Fall" possessive %}{% endcapture %}
{% capture fall_lastname %}{% author_link "Isabel Fall" link_text="Fall" %}{% endcapture %}
{% capture falls_lastname %}{% author_link "Isabel Fall" link_text="Fall" possessive %}{% endcapture %}
```

For co-authors, find the established capture in `_books/` instead of inventing one. The Strugatsky brothers are `arkady_and_boris_strugatsky` and `arkady_and_boris_strugatskys`: each first name is linked separately, and the second author carries the full name and `possessive`:

```liquid
{% capture arkady_and_boris_strugatskys %}{% author_link "Arkady Strugatsky" link_text="Arkady" %} and {% author_link "Boris Strugatsky" possessive %}{% endcapture %}
```

## Paragraph 2 Transition

Use the transition from paragraph 1 to paragraph 2 to move from the premise to the review's analysis or judgment:

**Goal**: Paragraph 1 gives an overview, the captures come next, and paragraph 2 continues the review. Do not repeat what paragraph 1 said.

**Approaches**:
- Continue a thought from paragraph 1
- Zoom in on a specific aspect
- Introduce the themes you'll discuss
- Start with your reaction/opinion

**Bad** (repetitive):
> P1: "This book follows a soldier named Kassad..."
> P2: "The book is about Kassad, a soldier who..."

**Good** (continues):
> P1: "This book follows a soldier named Kassad..."
> P2: "Kassad's story is military sci-fi at its best, but it's also our first hint that the Hegemony isn't what it seems."

## Paragraph Structure

- **Every sentence must support the paragraph's thesis.** A sentence that is
  actually a dig at a weakness doesn't belong in a paragraph arguing a strength ---
  even if it's true.
- **Preserve intentional logical buildup within a sentence.** If the author
  chains ideas (multiple storylines → expands the universe → bigger battles),
  splitting the chain can destroy the rhetorical flow.
- **Avoid vague claims** ("the action is tighter"). Prefer concrete specifics.

## One Spine Per Review

Drafting a thematic section usually surfaces three or four viable threads. Pick
**one as the spine** and use the others as evidence for it rather than giving
each equal weight. As a tiebreaker, choose the thread that captures what *this*
book adds to what the previous book already said.

In the *Count Zero* review the spine became "the evolution of power" --- humans →
corporations → AIs, each layer incomprehensible to the one below --- which demoted
the mammalian-certainty quote from thesis to evidence.

Use named comparisons to other authors' works in the main body when they strongly
match a theme or content, support the review's theme, or show where the author
was coming from or where their ideas went. Put short, surface-level references
in the "reminded me of..." paragraph near the end. Comparisons support the
review's own argument; never make a comparison to another book the review's
structure.

For a fast, light book with few standout ideas, keep the review compact and
center it on the one observation that mattered. Do not force a grand theme.

## Reviewing a Sequel

When reviewing book N of a series, do not restate the thesis of the review of
book N−1. It is redundant for anyone who read that review and filler for anyone
who did not.

The failure mode is **ping-pong**: prior book → this book → prior book → this
book, four subject switches in four sentences. The fix is one compressed
sentence for the earlier book (what it argued *and* how, together), then one
sentence that pivots --- then stay in the current book for good.

Worked example, from the *Count Zero* review:

> {{ neuromancer }} focused on power and its cost, taking us inside the
> Tessier-Ashpool dynasty to show how their quest for it had destroyed their
> humanity. {{ this_book }} views the same power from the outside.

## Cutting a Section

Outlines accumulate sections that duplicate work done elsewhere. During the
*Count Zero* pass a planned "the world" section was dropped entirely: two
sentences in the preceding paragraph ("in the dirt instead of in orbit: hiding
in abandoned malls, crawling through the Appalachian mountains, hanging out in
the projects") had already made the point. A full paragraph of additional
texture would only have slowed the turn into the section carrying the review's
real energy.

The leftover details are not wasted --- push concrete ones into the comparisons
section as quick hits.

## Common Sections

Reviews often include:
- **Themes** --- Analysis of major themes
- **Story** --- Plot discussion, pacing, what worked/didn't
- **Literary References** --- Connections to other works (generates backlinks)
- Per-story sections for anthologies

For anthologies and short-story collections, see
[COLLECTIONS.md](COLLECTIONS.md) --- collection reviews have their own structure
and ending conventions.

## Literary Comparisons

The "reminded me" section --- typically the last substantive section before the
close. It's a **signature** of these reviews (see `STYLE.md`), so a long one is
fine. Omit the section when no other work has a useful connection; do not
write one to fill the template.

- **Lead-in.** Open with a sentence like `{{ this_book }} reminded me of many
  other books.` (or "several others" / "a few others"). Don't jump straight into
  the comparisons.
- **Format varies with content.** Flowing prose for a few tightly-related
  works, sometimes multiple paragraphs if needed for clusters of related
  works.
- **Group by theme, not chronology** --- related works share a sentence joined with
  semicolons (e.g. an identity/consciousness cluster; "death when optional"; the
  author's own other work).
- **Digits for numbers:** "3 generations", "9 stories", "20 years."
- **Never close on a bare list** --- end on a sentence that states the point.
  Comparisons also get woven into the thematic sections as influence lists; don't
  trim those to hit a count either.

## Backlinks

When you mention another book, author, or series using the link tags, the site
generates backlinks. On the referenced work's page, a section appears: "Other
reviews that mention this book."

This is intentional and valuable. Comparing works builds a web of connections.

## Ending Pattern

Reviews often end with "what I'm reading next":

```markdown
Up next is {{ bankss }} {{ look_to_windward }} for my book club.
```

This creates a reading journal feel and generates another backlink.

Do not end by restating a theme as a generic slogan or adding a trite conclusion. End on something specific: a reaction, an unresolved concern, a recommendation, a detail from the text, or what comes next. If the last substantive paragraph already states the review's judgment, do not add a closing paragraph that explains it.
