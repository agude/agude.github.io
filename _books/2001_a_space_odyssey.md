---
date: 2026-12-31 11:10:08 -0800
title: "2001: A Space Odyssey"
book_authors: Arthur C. Clarke
series: Space Odyssey
book_number: 1
is_anthology: false
rating: 4
image: /books/covers/2001_a_space_odyssey.jpg
wikidata_qid: Q835341
isbn: "978-0-451-45799-8"
date_published: 1968-06
same_as_urls:
  - "https://en.wikipedia.org/wiki/2001%3A_A_Space_Odyssey_%28novel%29"
  - "https://www.goodreads.com/work/editions/208362"
  - "https://openlibrary.org/works/OL17365W"
  - "https://www.isfdb.org/cgi-bin/title.cgi?2485"
  - "https://www.librarything.com/work/2817510"
  - "https://www.google.com/search?kgmid=/m/05lg2_"
---

{% book_link page.title %}, by {% author_link page.book_authors link=false %}, is the first book in {% series_text page.series link=false %}.

{% capture this_book %}{% book_link page.title %}{% endcapture %}
{% capture the_author %}{% author_link page.book_authors link=false %}{% endcapture %}
{% capture the_authors %}{% author_link page.book_authors link=false possessive %}{% endcapture %}
{% capture author_last_name_text %}{{ page.book_authors | split: " " | last }}{% endcapture %}
{% capture the_authors_lastname %}{% author_link page.book_authors link=false link_text=author_last_name_text %}{% endcapture %}
{% capture the_authors_lastname_possessive %}{% author_link page.book_authors link=false link_text=author_last_name_text possessive %}{% endcapture %}
{% capture the_author_link %}{% author_link page.book_authors %}{% endcapture %}
{% capture the_authors_link %}{% author_link page.book_authors possessive %}{% endcapture %}
{% capture the_authors_lastname_link %}{% author_link page.book_authors link_text=author_last_name_text %}{% endcapture %}
{% capture the_authors_lastname_possessive_link %}{% author_link page.book_authors link_text=author_last_name_text possessive %}{% endcapture %}

{% capture this_series %}{% series_text page.series %}{% endcapture %}
