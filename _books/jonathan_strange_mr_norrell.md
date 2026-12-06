---
date: 2026-12-01
title: "Jonathan Strange & Mr Norrell"
book_authors: Susanna Clarke
series: "Strange & Norrell"
book_number: 1
is_anthology: false
rating: 2
image: /books/covers/jonathan_strange_mr_norrell.jpg
wikidata_qid: Q1474920
isbn: 978-0-7475-7055-4
date_published: 2004-09-08
awards:
  - hugo
  - locus
same_as_urls:
  - "https://en.wikipedia.org/wiki/Jonathan_Strange_%26_Mr_Norrell"
  - "http://www.jonathanstrange.com/"
  - "https://www.goodreads.com/work/editions/3921305"
  - "https://openlibrary.org/works/OL5703428W"
  - "https://www.isfdb.org/cgi-bin/title.cgi?153332"
  - "https://www.librarything.com/work/1060"
  - "https://www.google.com/search?kgmid=/m/040t6s"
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

{% capture grahame %}{% author_link "Kenneth Grahame" %}{% endcapture %}
{% capture grahames %}{% author_link "Kenneth Grahame" possessive %}{% endcapture %}
{% capture grahame_lastname %}{% author_link "Kenneth Grahame" link_text="Grahame" %}{% endcapture %}
{% capture grahames_lastname %}{% author_link "Kenneth Grahame" link_text="Grahame" possessive %}{% endcapture %}
{% capture the_wind_in_the_willows %}{% book_link "The Wind in the Willows" %}{% endcapture %}

{% capture tolkien %}{% author_link "J. R. R. Tolkien" %}{% endcapture %}
{% capture tolkiens %}{% author_link "J. R. R. Tolkien" possessive %}{% endcapture %}
{% capture tolkien_lastname %}{% author_link "J. R. R. Tolkien" link_text="Tolkien" %}{% endcapture %}
{% capture tolkiens_lastname %}{% author_link "J. R. R. Tolkien" link_text="Tolkien" possessive %}{% endcapture %}
{% capture the_lord_of_the_rings %}{% series_link "The Lord of the Rings" %}{% endcapture %}

{% capture alex %}{% author_link "A. N. Alex" %}{% endcapture %}
{% capture alexs %}{% author_link "A. N. Alex" possessive %}{% endcapture %}
{% capture alex_lastname %}{% author_link "A. N. Alex" link_text="Alex" %}{% endcapture %}
{% capture alexs_lastname %}{% author_link "A. N. Alex" link_text="Alex" possessive %}{% endcapture %}
{% capture a_mote_in_shadow %}{% book_link "A Mote in Shadow" %}{% endcapture %}

{% capture simmons %}{% author_link "Dan Simmons" %}{% endcapture %}
{% capture simmonss %}{% author_link "Dan Simmons" possessive %}{% endcapture %}
{% capture simmons_lastname %}{% author_link "Dan Simmons" link_text="Simmons" %}{% endcapture %}
{% capture simmonss_lastname %}{% author_link "Dan Simmons" link_text="Simmons" possessive %}{% endcapture %}
{% capture hyperion %}{% book_link "Hyperion" %}{% endcapture %}

{% capture brown %}{% author_link "Pierce Brown" %}{% endcapture %}
{% capture browns %}{% author_link "Pierce Brown" possessive %}{% endcapture %}
{% capture brown_lastname %}{% author_link "Pierce Brown" link_text="Brown" %}{% endcapture %}
{% capture browns_lastname %}{% author_link "Pierce Brown" link_text="Brown" possessive %}{% endcapture %}
{% capture red_rising %}{% book_link "Red Rising" %}{% endcapture %}

{% capture qntm %}{% author_link "qntm" %}{% endcapture %}
{% capture qntms %}{% author_link "qntm" possessive %}{% endcapture %}
{% capture qntm_lastname %}{% author_link "qntm" link_text="qntm" %}{% endcapture %}
{% capture qntms_lastname %}{% author_link "qntm" link_text="qntm" possessive %}{% endcapture %}
{% capture antimemetics %}{% book_link "There Is No Antimemetics Division" %}{% endcapture %}

{% capture dickens %}{% author_link "Charles Dickens" %}{% endcapture %}
{% capture dickenss %}{% author_link "Charles Dickens" possessive %}{% endcapture %}
{% capture dickens_lastname %}{% author_link "Charles Dickens" link_text="Dickens" %}{% endcapture %}
{% capture dickenss_lastname %}{% author_link "Charles Dickens" link_text="Dickens" possessive %}{% endcapture %}

{% capture sanderson %}{% author_link "Brandon Sanderson" %}{% endcapture %}
{% capture sandersons %}{% author_link "Brandon Sanderson" possessive %}{% endcapture %}
{% capture sanderson_lastname %}{% author_link "Brandon Sanderson" link_text="Sanderson" %}{% endcapture %}
{% capture sandersons_lastname %}{% author_link "Brandon Sanderson" link_text="Sanderson" possessive %}{% endcapture %}

{% capture keats %}{% author_link "John Keats" %}{% endcapture %}
{% capture keatss %}{% author_link "John Keats" possessive %}{% endcapture %}
{% capture keats_lastname %}{% author_link "John Keats" link_text="Keats" %}{% endcapture %}
{% capture keatss_lastname %}{% author_link "John Keats" link_text="Keats" possessive %}{% endcapture %}
