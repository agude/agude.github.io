---
date: 2026-12-10 17:44:05 -0800
title: Hotshot
book_authors: Peter Watts
series: Sunflower Cycle
book_number: 2
is_anthology: false
rating: 4
image: /books/covers/reach_for_infinity_cover.jpg
wikidata_qid: Q140810021
isbn: null
date_published: 2014-05-27
same_as_urls:
  - "https://www.goodreads.com/book/show/41146987"
  - "https://www.isfdb.org/cgi-bin/title.cgi?1735193"
  - "https://app.thestorygraph.com/books/78dd3d23-16a6-430b-bc4a-fb6eafb210dc"
---

{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is the second book in {% series_text page.series link=false %}.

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
