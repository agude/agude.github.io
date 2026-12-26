---
date: 2024-01-26 09:35:34 -0800
title: The Citadel of the Autarch
book_authors: Gene Wolfe
series: The Book of the New Sun
book_number: 4
rating: 4
image: /books/covers/the_citadel_of_the_autarch.jpg
wikidata_qid: Q3207442
isbn: 978-0-671-45251-3
date_published: 1983-01
same_as_urls:
  - "https://en.wikipedia.org/wiki/The_Citadel_of_the_Autarch"
  - "https://openlibrary.org/works/OL14871898W"
  - "https://www.isfdb.org/cgi-bin/title.cgi?2234"
  - "https://www.librarything.com/work/57479"
  - "https://www.google.com/search?kgmid=/m/02xgn0r"
---

{% book_link page.title %} is the fourth book in {% author_link
page.book_authors link=false possessive %} {% series_text page.series
link=false %} tetralogy. It follows Severian as he reaches the front in the
war against the Ascians and assumes the role of Autarch.

{% capture this_book %}{% book_link page.title %}{% endcapture %}
{% capture urth_new_sun %}{% book_link "The Urth of the New Sun" %}{% endcapture %}
{% capture shadow_torturer %}{% book_link "The Shadow of the Torturer" %}{% endcapture %}

{% capture author_last_name_text %}{{ page.book_authors | split: " " | last }}{% endcapture %}
{% capture the_authors_lastname %}{% author_link page.book_authors link=false link_text=author_last_name_text %}{% endcapture %}

{% capture le_guin %}{% author_link "Ursula K. Le Guin" %}{% endcapture %}
{% capture gaiman %}{% author_link "Neil Gaiman" %}{% endcapture %}
{% capture melville %}{% author_link "Herman Melville" link_text="Melville" %}{% endcapture %}

{{ this_book }} is the final book in the original series, and halfway through
I was worried {{ the_authors_lastname }} wouldn't be able to wrap it up
successfully. By the end, I thought he had done a marvelous job tying up
almost all the loose ends while leaving just enough of the mysteries to give
the world depth.

One mystery left unsolved is the nature of the megatherians---the gigantic
beings that are trying to enslave humanity and who have enslaved the Ascians.
Are they Lovecraftian horrors from beyond the void, or humans who became
something more? Even here there are enough hints to let me ponder the question
without feeling hopeless. I think the megatherians are post-humans, and that
Baldanders's ever increasing size and exit from the narrative into the water
hints he is on the way to becoming one.

Overall I enjoyed The Book of the New Sun, although I don't rate it as highly
as {{ le_guin }}[^melville] or {{ gaiman }}[^best] do. The interplay of
writing and setting worked really well, and the stories have lingered in my
mind even after finishing. I hear the sequel, {{ urth_new_sun }}, answers more
questions in a different style. I look forward to reading it.

[^melville]:
    {% citedquote
      author_first="Ursula K."
      author_last="Le Guin"
      work_title="Jacket blurb"
      container_title="The Urth of the New Sun"
      edition="Hardcover"
      publisher="Tor"
      date="1987"
    %}
    {{ the_authors_lastname }} is our {{ melville }}.
    {% endcitedquote %}

[^best]:
    {% citedquote
      author_first="Neil"
      author_last="Gaiman"
      work_title="Gene Wolfe by Neil Gaiman"
      container_title="The Guardian"
      date="2011-05-13"
      url="https://www.theguardian.com/books/2011/may/13/gene-wolfe-hero-neil-gaiman-sf"
    %}
    Years later, [Michael Dirda](https://en.wikipedia.org/wiki/Michael_Dirda)
    of the Washington Post would call it [referring to {{ shadow_torturer }}]
    'The greatest fantasy novel written by an American,' and he would be
    right.
    {% endcitedquote %}
