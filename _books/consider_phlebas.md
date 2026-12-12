---
date: 2023-09-10
title: Consider Phlebas
book_authors: Iain M. Banks
series: Culture
book_number: 1
rating: 2
image: /books/covers/consider_phlebas.jpg
wikidata_qid: Q261728
isbn: 978-0-333-45430-5
date_published: 1987
same_as_urls:
  - "https://en.wikipedia.org/wiki/Consider_Phlebas"
  - "https://openlibrary.org/works/OL8368432W"
  - "https://www.isfdb.org/cgi-bin/title.cgi?2200"
  - "https://www.librarything.com/work/18595"
  - "https://www.google.com/search?kgmid=/m/0g05x"
---

I've been meaning to read {% author_link page.book_authors link=false
link_text="Banks" possessive %} {% series_text page.series link=false %} for
more than two decades, so I was excited to finally get started. Unfortunately,
{% book_link page.title %} was not a great introduction.

{% capture this_book %}{% book_link page.title %}{% endcapture %}

{% capture author_last_name_text %}{{ page.book_authors | split: " " | last }}{% endcapture %}
{% capture the_authors_lastname %}{% author_link page.book_authors link=false link_text=author_last_name_text %}{% endcapture %}
{% capture the_authors_lastname_possessive %}{% author_link page.book_authors link=false link_text=author_last_name_text possessive %}{% endcapture %}
{% capture c2 %}{% book_link "The Player of Games" %}{% endcapture %}

The book is considered a "space opera", and there are some hints at
interesting, grand ideas: a ship that can set off every warhead on board to
send a coded message while still escaping the blast, a truly galactic scale
war, and giant trains used as underground command centers. But the story
itself feels small compared to those ideas. It is the story of one man, Horza.

Horza bumbles his way from situation to situation, each one worse than the
last. He is unlikable, unskilled, and has little impact on the world.[^banks]
His vignettes are nasty, brutish, and short. {{ the_authors_lastname_possessive }} use of violence and
gruesome imagery---something [he is infamous for][wasp]---is off putting.

[wasp]: https://en.wikipedia.org/wiki/The_Wasp_Factory

[^banks]: {{ the_authors_lastname }} says this is the point:

    {% citedquote
      work_title="Interview with Iain M. Banks"
      url="https://web.archive.org/web/20071223184232/http://homepages.compuserve.de/Mostral/interviews/starlog94.htm"
    %}
    I've read so many SF books where the action is terribly, terribly
    important to the fate of everyone and everything. That fate of a whole
    planet can hang on the outcome of a protagonist's actions. Sometimes,
    the fate of the entire universe! Well, if you look at history, this is
    very unusual indeed. What usually happens is that people suffer and die
    and get involved in all sorts of mayhem and catastrophe and it doesn't
    make that much difference in the end.

    That was one of the ideas behind {{ this_book }}.
    {% endcitedquote %}

I think that Horza's bleak reality is supposed to contrast with his belief
that his side of the war is the more enlightened one, but it was just
unpleasant to read about him _drowning in literal shit_ and _having his
fingers chewed off_.

I hope that {{ c2 }} is better.
