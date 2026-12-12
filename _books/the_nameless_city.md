---
date: 2024-11-16 14:53:37 -0800
title: The Nameless City
book_authors: H. P. Lovecraft
series: Cthulhu Mythos
book_number: 2
rating: 3
image: /books/covers/the_nameless_city.jpg
wikidata_qid: Q1112623
isbn: null
date_published: 1921-11-01
same_as_urls:
  - "https://en.wikipedia.org/wiki/The_Nameless_City"
  - "https://www.isfdb.org/cgi-bin/title.cgi?41881"
  - "https://www.google.com/search?kgmid=/m/05qlc5"
---

{% book_link page.title %} is a short story by {% author_link
page.book_authors link=false %} set in {% series_text page.series link=false
%}. It follows an unnamed narrator who discovers a mysterious ancient city and
ventures deep beneath its surface.

{% capture this_book %}{% book_link page.title %}{% endcapture %}
{% capture the_author %}{% author_link page.book_authors link=false %}{% endcapture %}
{% capture series %}{% series_text page.series link=false %}{% endcapture %}

{% capture the_authors_link %}{% author_link page.book_authors possessive %}{% endcapture %}
{% capture author_last_name_text %}{{ page.book_authors | split: " " | last }}{% endcapture %}
{% capture the_authors_lastname_possessive_link %}{% author_link page.book_authors link_text=author_last_name_text possessive %}{% endcapture %}

{% capture botns %}{% series_link "The Book of the New Sun" %}{% endcapture %}
{% capture wolfe %}{% author_link "Gene Wolfe" %}{% endcapture %}

{% capture matter %}{% book_link "Matter" %}{% endcapture %}
{% capture banks_short %}{% author_link "Iain M. Banks" possessive link_text="Banks" %}{% endcapture %}

{% capture this_city %}{{ the_authors_lastname_possessive_link }} city{% endcapture %}
{% capture that_city %}{{ banks_short }} city{% endcapture %}

{{ this_book }} reminded me of {{ botns }}. {{ the_author }} used a blend of
real historical elements with fictional ones to build a convincing world, just
as {{ wolfe }} does with his archaic English and real-world locations.

When I reviewed {{ matter }}, I noted that its Nameless City was likely
inspired by {{ this_book }}. The similarities are:

- Both cities lie buried underground and survived a "deluge"---{{ this_city }}
  being literally [antediluvian][antediluvian_wiki], while {{ that_city }} was
  unearthed beneath the Hyeng-zhar waterfall.

- Both contain ancient sarcophagi housing primeval evils that lingers across
  uncountable eons.

- Both stories emphasize humanity's insignificance when confronted with these
  ancient civilizations.

[antediluvian_wiki]: https://en.wikipedia.org/wiki/Antediluvian

This was an interesting short story, even though horror is not one of my
favorite genres. Given {{ the_authors_link }} massive influence on speculative
fiction of all genres, I plan to read more stories from the {{ series }} to
better understand his impact on the field.
