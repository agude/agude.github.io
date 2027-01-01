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

{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is the first book in {% series_text page.series link=false %}.

{% capture this_book %}{% book_link page.title %}{% endcapture %}
{% capture this_book_short %}{% book_link page.title link_text="2001" %}{% endcapture %}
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

{% capture childhood_s_end %}{% book_link "Childhood's End" %}{% endcapture %}
{% capture the_sentinel %}{% short_story_link "The Sentinel" %}{% endcapture %}
{% capture encounter_in_the_dawn %}{% short_story_link "Encounter in the Dawn" %}{% endcapture %}
{% capture breaking_strain %}{% short_story_link "Breaking Strain" %}{% endcapture %}

{% capture heinlein %}{% author_link "Robert A. Heinlein" %}{% endcapture %}
{% capture heinleins %}{% author_link "Robert A. Heinlein" possessive %}{% endcapture %}
{% capture heinlein_lastname %}{% author_link "Robert A. Heinlein" link_text="Heinlein" %}{% endcapture %}
{% capture heinleins_lastname %}{% author_link "Robert A. Heinlein" link_text="Heinlein" possessive %}{% endcapture %}
{% capture the_moon_is_a_harsh_mistress %}{% book_link "The Moon Is a Harsh Mistress" %}{% endcapture %}

{% capture bradbury %}{% author_link "Ray Bradbury" %}{% endcapture %}
{% capture bradburys %}{% author_link "Ray Bradbury" possessive %}{% endcapture %}
{% capture bradbury_lastname %}{% author_link "Ray Bradbury" link_text="Bradbury" %}{% endcapture %}
{% capture bradburys_lastname %}{% author_link "Ray Bradbury" link_text="Bradbury" possessive %}{% endcapture %}
{% capture fahrenheit_451 %}{% book_link "Fahrenheit 451" %}{% endcapture %}

{% capture pohl %}{% author_link "Frederik Pohl" %}{% endcapture %}
{% capture pohls %}{% author_link "Frederik Pohl" possessive %}{% endcapture %}
{% capture pohl_lastname %}{% author_link "Frederik Pohl" link_text="Pohl" %}{% endcapture %}
{% capture pohls_lastname %}{% author_link "Frederik Pohl" link_text="Pohl" possessive %}{% endcapture %}
{% capture gateway %}{% book_link "Gateway" %}{% endcapture %}

{% capture watts %}{% author_link "Peter Watts" %}{% endcapture %}
{% capture wattss %}{% author_link "Peter Watts" possessive %}{% endcapture %}
{% capture watts_lastname %}{% author_link "Peter Watts" link_text="Watts" %}{% endcapture %}
{% capture wattss_lastname %}{% author_link "Peter Watts" link_text="Watts" possessive %}{% endcapture %}
{% capture blindsight %}{% book_link "Blindsight" %}{% endcapture %}

{% capture homer %}{% author_link "Homer" %}{% endcapture %}
{% capture homers %}{% author_link "Homer" possessive %}{% endcapture %}
{% capture homer_lastname %}{% author_link "Homer" link_text="Homer" %}{% endcapture %}
{% capture homers_lastname %}{% author_link "Homer" link_text="Homer" possessive %}{% endcapture %}
{% capture the_odyssey %}{% book_link "The Odyssey" %}{% endcapture %}

{% capture banks %}{% author_link "Iain M. Banks" %}{% endcapture %}
{% capture bankss %}{% author_link "Iain M. Banks" possessive %}{% endcapture %}
{% capture banks_lastname %}{% author_link "Iain M. Banks" link_text="Banks" %}{% endcapture %}
{% capture bankss_lastname %}{% author_link "Iain M. Banks" link_text="Banks" possessive %}{% endcapture %}
{% capture culture %}{% series_link "Culture" %}{% endcapture %}
{% capture excession %}{% book_link "Excession" %}{% endcapture %}

{% capture wells %}{% author_link "H. G. Wells" %}{% endcapture %}
{% capture wellss %}{% author_link "H. G. Wells" possessive %}{% endcapture %}
{% capture wells_lastname %}{% author_link "H. G. Wells" link_text="Wells" %}{% endcapture %}
{% capture wellss_lastname %}{% author_link "H. G. Wells" link_text="Wells" possessive %}{% endcapture %}
{% capture the_war_of_the_worlds %}{% book_link "The War of the Worlds" %}{% endcapture %}

{% capture welles %}{% author_link "Orson Welles" %}{% endcapture %}
{% capture welless %}{% author_link "Orson Welles" possessive %}{% endcapture %}
{% capture welles_lastname %}{% author_link "Orson Welles" link_text="Welles" %}{% endcapture %}
{% capture welless_lastname %}{% author_link "Orson Welles" link_text="Welles" possessive %}{% endcapture %}

{% capture melville %}{% author_link "Herman Melville" %}{% endcapture %}
{% capture melvilles %}{% author_link "Herman Melville" possessive %}{% endcapture %}
{% capture melville_lastname %}{% author_link "Herman Melville" link_text="Melville" %}{% endcapture %}
{% capture melvilles_lastname %}{% author_link "Herman Melville" link_text="Melville" possessive %}{% endcapture %}
{% capture moby_dick %}{% book_link "Moby Dick" %}{% endcapture %}

{% capture verne %}{% author_link "Jules Verne" %}{% endcapture %}
{% capture vernes %}{% author_link "Jules Verne" possessive %}{% endcapture %}
{% capture verne_lastname %}{% author_link "Jules Verne" link_text="Verne" %}{% endcapture %}
{% capture vernes_lastname %}{% author_link "Jules Verne" link_text="Verne" possessive %}{% endcapture %}
{% capture twenty_thousand_leagues_under_the_seas %}{% book_link "Twenty Thousand Leagues Under the Seas" %}{% endcapture %}

{% capture movie_2001 %}{% movie_title "2001: A Space Odyssey" %}{% endcapture %}

I started reading {{ this_book }} right after {{ pohls_lastname }} {{ gateway
}} in an attempt to end the year on a high note. {{ the_authors_lastname }}
was my first "favorite author" and, along with {{ bradbury_lastname }}, one of
the authors that got me into reading science fiction in the first place. And I
credit sci-fi, and therefore {{ the_authors_lastname }}, with putting me on
the path to becoming a scientist. So I was very hopeful for my re-read of {{
this_book_short }}. It's great, but it's missing that special something.

One of the things I love about {{ the_authors_lastname }} is how simple his
prose is. It's something I noticed during my re-read of {{ childhood_s_end }}
and it's even more stark here: {{ this_book }} reads almost like a science
documentary. Entire chapters are just narrations about space, or ships, or
stars. In a way it reminds me of the scientific chapters in {{
melvilles_lastname }} {{ moby_dick }} or {{ vernes_lastname }} {{
twenty_thousand_leagues_under_the_seas }}. <!-- I think we need to mix these
two paragraphs together. The documentary reinforces the scientist part. -->
But this leaves the book pretty light in terms of story. Much like {{
bradburys_lastname }} {{ fahrenheit_451 }}, this book is a series of
vignettes. But {{ the_authors_lastname_possessive }} work better because each
one is essentially a self-contained story.[^story] First the ape-men, then the
discovery of TMA-1, then _Discovery_'s trip to Saturn, and finally the Star
Child section.

The entirety of the section where HAL 9000 plots to and then kills the crew is
about 40 pages from first hints to final shutting down.

[^story]:
    It is not quite a fix up, but the ape-men section is based on {{
    the_authors_lastname_possessive }} earlier short story {{
    encounter_in_the_dawn }}, the TMA-1 section is based on {{ the_sentinel
    }}, and the _Discovery_ is loosely based on {{ breaking_strain }}.
