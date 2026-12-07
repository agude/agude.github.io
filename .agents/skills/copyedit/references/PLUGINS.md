# Plugin Reference

Use this reference when editing Liquid tags in book reviews on alexgude.com.

## Contents

- [Source of Truth](#source-of-truth)
- [Quick Reference](#quick-reference)
- [Book Links](#book-links)
- [Author Links](#author-links)
- [Series Links](#series-links)
- [Series Text](#series-text)
- [Short Story Links](#short-story-links)
- [Short Story Titles (no link)](#short-story-titles-no-link)
- [Media Titles](#media-titles)
- [Rating Stars](#rating-stars)
- [Citations](#citations)
- [Cited Quotes](#cited-quotes)
- [Capture Blocks](#capture-blocks)
- [Common Capture Patterns](#common-capture-patterns)
- [Important Notes](#important-notes)

## Source of Truth

Treat `_plugins/src/` as the source of truth. For a tag's full syntax and
behavior, read the corresponding source file or directory:

- `_plugins/src/content/books/tags/` --- book_link, related tags
- `_plugins/src/content/authors/tags/` --- author_link
- `_plugins/src/content/series/tags/` --- series_link, series_text
- `_plugins/src/content/short_stories/tags/` --- short_story_link, short_story_title
- `_plugins/src/ui/tags/` --- citation, citedquote, rating_stars, movie_title,
  game_title, tv_show_title, units

Use the **plugin-navigator** skill to navigate between plugin source files and
their tests:

- `.claude/skills/plugin-navigator/scripts/test-for-plugin` --- find tests for a plugin
- `.claude/skills/plugin-navigator/scripts/plugin-for-test` --- find plugin for a test
- `.claude/skills/plugin-navigator/scripts/coverage-stats` --- see test coverage

## Quick Reference

The examples below cover common usage. Check the source files for all options.

## Book Links

```liquid
{% book_link "Book Title" %}
{% book_link "Book Title" link_text="custom text" %}
{% book_link "Book Title" author="Author Name" %}  # disambiguate same titles
{% book_link "Book Title" cite=false %}  # no <cite> wrapper
```

Output: `<cite class="book-title"><a href="...">Book Title</a></cite>`

## Author Links

```liquid
{% author_link "Full Name" %}
{% author_link "Full Name" possessive %}  # adds 's
{% author_link "Full Name" link_text="Lastname" %}
{% author_link "Full Name" link_text="Lastname" possessive %}
{% author_link "Full Name" link=false %}  # styled name, no link
```

Examples:

- `{% author_link "Iain M. Banks" %}` → Iain M. Banks (linked)
- `{% author_link "Iain M. Banks" possessive %}` → Iain M. Banks's
- `{% author_link "Iain M. Banks" link_text="Banks" %}` → Banks (linked)
- `{% author_link "Iain M. Banks" link_text="Banks" possessive %}` → Banks's

## Series Links

```liquid
{% series_link "Series Name" %}
{% series_link "Series Name" link_text="the series" %}
```

Output: `<a href="..."><span class="book-series">Series Name</span></a>`

## Series Text

Renders a series name with appropriate prefix ("the") and suffix ("series"),
auto-detected from the name. Use `link=false` for unlinked styled spans.

```liquid
{% series_text "Series Name" %}
{% series_text page.series link=false %}
```

- "Foundation" → "the Foundation series"
- "The Expanse" → "The Expanse series" (no extra "the")
- "Dune Saga" → "the Dune Saga" (no "series" — name contains type word)

## Short Story Links

Use `short_story_link` for every short-story mention in prose, including
stories no review covers. It links to the story's heading in its anthology
review when one exists and renders a plain `<cite>` otherwise.

```liquid
{% short_story_link "Story Title" %}
{% short_story_link "Story Title" from_book="Anthology Name" %}  # disambiguate
```

## Short Story Headings

Use `short_story_title` only for a story's `###` heading in an anthology
review:

```liquid
### {% short_story_title "Story Title" %}
```

It emits a `{#story-title}` anchor that `short_story_link` targets. In prose
or a capture, that anchor prints as literal text. Use it inline only with
`no_id`, and only where a link is wrong: a mention of the story on its own
anthology page, or a title wrapped in an external link
(`[{% short_story_title "Lena" no_id %}][lena_story]`).

## Media Titles

Movie, game, and TV show tags render styled titles without links:

```liquid
{% movie_title "The Matrix" %}
{% game_title "Elden Ring" %}
{% tv_show_title "The Wire" %}
```

The movie tag renders `<cite class="movie-title">The Matrix</cite>`. The game
and TV show tags use the classes `game-title` and `tv-show-title`, respectively.

## Rating Stars

```liquid
{% rating_stars 4 %}
```

Used in anthology reviews to rate individual stories.

## Citations

Use `citation` for inline citations.

```liquid
{% citation
  author_first="John"
  author_last="Doe"
  work_title="Article Title"
  container_title="Journal Name"
  date="2024"
  url="https://example.com"
%}
```

**All citation parameters** (shared by `citation` and `citedquote`):

<!-- prettier-ignore -->
| Parameter | Purpose |
|---|---|
| `author_first` | Author's first name |
| `author_last` | Author's last name |
| `author_handle` | Author handle (alternative to name) |
| `work_title` | Title of the work |
| `container_title` | Publication, journal, or website name |
| `editor` | Editor name (rendered as "Edited by ...") |
| `edition` | Edition info (e.g., "2nd", "Revised") |
| `volume` | Volume number |
| `number` | Issue number |
| `publisher` | Publisher name |
| `date` | Publication date |
| `first_page` | Starting page number |
| `last_page` | Ending page number |
| `page` | Single page number |
| `doi` | DOI (auto-linked) |
| `url` | URL (used as link and blockquote cite) |
| `access_date` | Access date for web sources |

Any other parameter, or a parameter given twice, stops the build.

## Cited Quotes

Use `citedquote` for attributed block quotes. It accepts the citation
parameters above and requires at least one. The content between its tags is
processed as Markdown.

```liquid
{% citedquote
  author_first="John"
  author_last="Keats"
  work_title="Hyperion"
  date="1820"
  url="https://example.com"
%}
"None can usurp this height," returned that shade,
"But those to whom the miseries of the world
Are misery, and will not let them rest."
{% endcitedquote %}
```

## Capture Blocks

Capture blocks are standard Liquid, not a custom plugin. Use them to define
reusable variables:

```liquid
{% capture varname %}content here{% endcapture %}
```

Use the variable later in the text as `{{ varname }}`.

## Common Capture Patterns

```liquid
# The current book
{% capture this_book %}<cite class="book-title">{{ page.title }}</cite>{% endcapture %}

# The author (various forms)
{% capture the_author %}<span class="author-name">{{ page.book_authors }}</span>{% endcapture %}
{% capture the_authors_lastname %}<span class="author-name">{{ page.book_authors | split: " " | last }}</span>{% endcapture %}
{% capture the_authors_lastname_possessive %}<span class="author-name">{{ page.book_authors | split: " " | last }}</span>'s{% endcapture %}

# Other books
{% capture other_book %}{% book_link "Other Book" %}{% endcapture %}

# Other authors (possessive lastname is common)
{% capture bankss %}{% author_link "Iain M. Banks" possessive %}{% endcapture %}
{% capture banks_lastname %}{% author_link "Iain M. Banks" link_text="Banks" %}{% endcapture %}
{% capture bankss_lastname %}{% author_link "Iain M. Banks" link_text="Banks" possessive %}{% endcapture %}

# Series
{% capture culture %}{% series_link "Culture" %}{% endcapture %}
```

## Important Notes

1. **Preserve tags exactly**: When editing, do not modify Liquid tags.
2. **Spacing matters**: Use `{{ varname }}`, not `{{varname}}`.
3. **Quotes**: Use double quotes for tag arguments.
4. **First paragraph**: Follow the constraints in [BOOK-REVIEWS.md](BOOK-REVIEWS.md). Inline plugin tags can appear in the first paragraph, but capture variables cannot; the first paragraph becomes the excerpt.
5. **Unreviewed books/authors are fine**: `book_link`, `author_link`, and `series_link` work whether or not the referenced book, author, or series has a page on the site. If no page exists, the tag renders styled text without a link. Always use the plugin tags — never fall back to raw HTML for unreviewed works.
