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

{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is the first book in {% series_text page.series link=false %}. It follows
Jonathan Strange and Gilbert Norrell as they try to reignite the long-gone
magic of England in the 19th century.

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

{% capture austen %}{% author_link "Jane Austen" %}{% endcapture %}
{% capture austens %}{% author_link "Jane Austen" possessive %}{% endcapture %}
{% capture austen_lastname %}{% author_link "Jane Austen" link_text="Austen" %}{% endcapture %}
{% capture austens_lastname %}{% author_link "Jane Austen" link_text="Austen" possessive %}{% endcapture %}

{% capture sanderson %}{% author_link "Brandon Sanderson" %}{% endcapture %}
{% capture sandersons %}{% author_link "Brandon Sanderson" possessive %}{% endcapture %}
{% capture sanderson_lastname %}{% author_link "Brandon Sanderson" link_text="Sanderson" %}{% endcapture %}
{% capture sandersons_lastname %}{% author_link "Brandon Sanderson" link_text="Sanderson" possessive %}{% endcapture %}

{% capture keats %}{% author_link "John Keats" %}{% endcapture %}
{% capture keatss %}{% author_link "John Keats" possessive %}{% endcapture %}
{% capture keats_lastname %}{% author_link "John Keats" link_text="Keats" %}{% endcapture %}
{% capture keatss_lastname %}{% author_link "John Keats" link_text="Keats" possessive %}{% endcapture %}

{{ this_book }} is a pastiche of 19th century writers---especially {{
austen_lastname }} and {{ dickens_lastname }}---and it is very successful as
such. {{ the_authors_lastname }} nails the format: it's long, it's split into
three volumes, it's pacing is slow, it tries to capture the entire world the
novel takes place in. And that success is why I didn't love it. I'm not a fan
of the 19th century novel.

Reading the book felt like exercise to me: I would tell myself "Ok, you just
need to read for 30 minutes and then you can go about your day" like I was
training for a marathon I didn't particularly want to run in. But because I
was the one that suggested this book for my club, I had to get through it.

There were things I enjoyed in the slog. The characters are excellent, and
Norrell particularly is very well done. While I at first found him boring (and
consequently one of the reasons the first volume is so hard to get through),
my opinion on him changed as he did. I was almost gleeful when it looked like
he was going to get his comeuppance, sad for him when he destroyed his
relationship with his only friend and fellow magician Strange, and happy when
he found some redemption with Strange when they were cursed together. <!--
Ugg. This following sentence reads horribly. Try hard. --> Norrell only gets
that chance at redemption because {{ the_author }} cleverly works in the
importance of names in folklore into her book.

Another things I loved in the novel is how {{ the_author }} uses the
importance of names in magic from European folklore.

Folklore is full of [the magical power of names][true_names], for example
[Rumpelstiltskin][rumpelstiltskin] where the girl is only freed once she
learns the name of her magical helper.[^atu] The Gentleman with the
Thistledown Hair is a prime example of this, as he never gives his name, which
would give the characters power over him. But it's everywhere in the novel.
Strange is cursed into darkness, but because the curse is directed at "the
English Magician" instead of his true name, it snares Norrell too once he gets
close. The same imprecision snags both Uskglass and Stephen Black a few pages
later.

[true_names]: https://en.wikipedia.org/wiki/True_name#Folklore_and_literature
[rumpelstiltskin]: https://en.wikipedia.org/wiki/Rumpelstiltskin

[^atu]:
    It is such a common motif it gets a [Aarne--Thompson--Uther
    Index][atu_wiki] entry: "ATU 500: _The Name of the Supernatural Helper_"

[atu_wiki]: https://en.wikipedia.org/wiki/Aarne%E2%80%93Thompson%E2%80%93Uther_Index

But the name motif is strongest with the pairing of John Uskglass and Stephen
Black. Uskglass is the human and fairy king of old and the father of English
magic, while Black is a former slave and now servant to Sir Walter Pole.

I appreciated the symmetry of Uskglass and Black. Both are nameless, and
therefore able to be kidnapped by fairies, following folklore on how a
baptized name protects the child.
