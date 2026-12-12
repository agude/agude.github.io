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

{%- comment -%}

1. Dagon

2. The Nameless City

3. The Call of Cthulhu

4. The Dunwich Horror

5. The Colour Out of Space

6. The Whisperer in Darkness

7. The Shadow over Innsmouth

8. At the Mountains of Madness

9. The Dreams in the Witch House

10. The Shadow out of Time

11. The Haunter of the Dark

OR

1. "Dagon" (1919)

2. "The Temple" (1920)

3. "The Nameless City" (1921)

4. "The Tomb" (1922)

5. "The Festival" (1923)

6. "The Hound" (1924)

7. "The Unnamable" (1925)

8. "The Call of Cthulhu" (1926)

9. "Cool Air" (1926)

10. "The Colour Out of Space" (1927)

11. "Pickman's Model" (1927)

12. "The Dunwich Horror" (1928)

13. "The Whisperer in Darkness" (1930)

14. "The Strange High House in the Mist" (1931)

15. "The Dreams in the Witch House" (1932)

16. "The Shadow over Innsmouth" (1934)

17. "At the Mountains of Madness" (1935)

18. "The Shadow Out of Time" (1936)

19. "The Haunter of the Dark" (1936)

20. "The Thing on the Doorstep" (1937)

{%- endcomment -%}
