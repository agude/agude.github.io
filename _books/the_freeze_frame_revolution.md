---
date: 2026-12-16 11:43:44 -0800
title: The Freeze-Frame Revolution
book_authors: Peter Watts
series: Sunflower Cycle
book_number: 2
is_anthology: false
rating: 4
image: /books/covers/the_freeze_frame_revolution.jpg
wikidata_qid: Q62604562
isbn: 978-1-61696-252-4
date_published: 2018-06
same_as_urls:
  - "https://openlibrary.org/works/OL19359160W"
  - "https://www.isfdb.org/cgi-bin/title.cgi?2358638"
  - "https://www.librarything.com/work/20871867"
---

{% book_link page.title %}, by {% author_link page.book_authors link=false %}, is the second book in {% series_text page.series link=false %}.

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

{% capture hotshot %}{% book_link "Hotshot" %}{% endcapture %}
{% capture blindsight %}{% book_link "Blindsight" %}{% endcapture %}

{% capture simmons %}{% author_link "Dan Simmons" %}{% endcapture %}
{% capture simmonss %}{% author_link "Dan Simmons" possessive %}{% endcapture %}
{% capture simmons_lastname %}{% author_link "Dan Simmons" link_text="Simmons" %}{% endcapture %}
{% capture simmonss_lastname %}{% author_link "Dan Simmons" link_text="Simmons" possessive %}{% endcapture %}
{% capture hyperion %}{% book_link "Hyperion" %}{% endcapture %}

{% capture le_guin %}{% author_link "Ursula K. Le Guin" %}{% endcapture %}
{% capture le_guins %}{% author_link "Ursula K. Le Guin" possessive %}{% endcapture %}
{% capture le_guin_lastname %}{% author_link "Ursula K. Le Guin" link_text="Le Guin" %}{% endcapture %}
{% capture le_guins_lastname %}{% author_link "Ursula K. Le Guin" link_text="Le Guin" possessive %}{% endcapture %}
{% capture the_left_hand_of_darkness %}{% book_link "The Left Hand of Darkness" %}{% endcapture %}

{% capture williams %}{% author_link "Walter Jon Williams" %}{% endcapture %}
{% capture williamss %}{% author_link "Walter Jon Williams" possessive %}{% endcapture %}
{% capture williams_lastname %}{% author_link "Walter Jon Williams" link_text="Williams" %}{% endcapture %}
{% capture williamss_lastname %}{% author_link "Walter Jon Williams" link_text="Williams" possessive %}{% endcapture %}
{% capture city_on_fire %}{% book_link "City on Fire" %}{% endcapture %}

{% capture clarke %}{% author_link "Arthur C. Clarke" %}{% endcapture %}
{% capture clarkes %}{% author_link "Arthur C. Clarke" possessive %}{% endcapture %}
{% capture clarke_lastname %}{% author_link "Arthur C. Clarke" link_text="Clarke" %}{% endcapture %}
{% capture clarkes_lastname %}{% author_link "Arthur C. Clarke" link_text="Clarke" possessive %}{% endcapture %}
{% capture space_odyssey %}{% book_link "2001: A Space Odyssey" %}{% endcapture %}

{% capture reynolds %}{% author_link "Alastair Reynolds" %}{% endcapture %}
{% capture reynoldss %}{% author_link "Alastair Reynolds" possessive %}{% endcapture %}
{% capture reynolds_lastname %}{% author_link "Alastair Reynolds" link_text="Reynolds" %}{% endcapture %}
{% capture reynoldss_lastname %}{% author_link "Alastair Reynolds" link_text="Reynolds" possessive %}{% endcapture %}
{% capture house_of_suns %}{% book_link "House of Suns" %}{% endcapture %}
