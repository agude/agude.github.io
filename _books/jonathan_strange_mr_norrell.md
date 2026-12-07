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
is the first book in {% series_text page.series link=false %}. Set in
19th-century England, it tells how Jonathan Strange and Gilbert Norrell try to
reignite the country's long-gone magic, and their conflict about the proper
way to do it.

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
{% capture piranesi %}{% book_link "Piranesi" %}{% endcapture %}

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
{% capture pride_and_prejudice %}{% book_link "Pride and Prejudice" %}{% endcapture %}

{% capture sanderson %}{% author_link "Brandon Sanderson" %}{% endcapture %}
{% capture sandersons %}{% author_link "Brandon Sanderson" possessive %}{% endcapture %}
{% capture sanderson_lastname %}{% author_link "Brandon Sanderson" link_text="Sanderson" %}{% endcapture %}
{% capture sandersons_lastname %}{% author_link "Brandon Sanderson" link_text="Sanderson" possessive %}{% endcapture %}
{% capture mistborn %}{% series_link "Mistborn" %}{% endcapture %}

{% capture keats %}{% author_link "John Keats" %}{% endcapture %}
{% capture keatss %}{% author_link "John Keats" possessive %}{% endcapture %}
{% capture keats_lastname %}{% author_link "John Keats" link_text="Keats" %}{% endcapture %}
{% capture keatss_lastname %}{% author_link "John Keats" link_text="Keats" possessive %}{% endcapture %}

{% capture arthur_clarke %}{% author_link "Arthur C. Clarke" %}{% endcapture %}
{% capture arthur_clarkes %}{% author_link "Arthur C. Clarke" possessive %}{% endcapture %}
{% capture arthur_clarke_lastname %}{% author_link "Arthur C. Clarke" link_text="Clarke" %}{% endcapture %}
{% capture arthur_clarkes_lastname %}{% author_link "Arthur C. Clarke" link_text="Clarke" possessive %}{% endcapture %}
{% capture nine_billion_names %}{% short_story_link "The Nine Billion Names of God" %}{% endcapture %}
{% capture taboo_link %}[{% short_story_title "SCP-4000: Taboo" no_id %}][taboo]{% endcapture %}

{% capture le_guin %}{% author_link "Ursula K. Le Guin" %}{% endcapture %}
{% capture le_guins %}{% author_link "Ursula K. Le Guin" possessive %}{% endcapture %}
{% capture le_guin_lastname %}{% author_link "Ursula K. Le Guin" link_text="Le Guin" %}{% endcapture %}
{% capture le_guins_lastname %}{% author_link "Ursula K. Le Guin" link_text="Le Guin" possessive %}{% endcapture %}
{% capture wizard_of_earthsea %}{% book_link "A Wizard of Earthsea" %}{% endcapture %}

{% capture grahame_smith %}{% author_link "Seth Grahame-Smith" %}{% endcapture %}
{% capture grahame_smiths %}{% author_link "Seth Grahame-Smith" possessive %}{% endcapture %}
{% capture grahame_smith_lastname %}{% author_link "Seth Grahame-Smith" link_text="Grahame-Smith" %}{% endcapture %}
{% capture grahame_smiths_lastname %}{% author_link "Seth Grahame-Smith" link_text="Grahame-Smith" possessive %}{% endcapture %}
{% capture pride_and_zombies %}{% book_link "Pride and Prejudice and Zombies" %}{% endcapture %}

[taboo]: https://scp-wiki.wikidot.com/taboo

{{ this_book }} is a pastiche of 19th-century writers---especially {{
austen_lastname }} and {{ dickens_lastname }}---and is very successful as
such. {{ the_authors_lastname }} nails the format: it's long, it's split into
three volumes, its pacing is slow, it tries to capture the entire world the
novel takes place in. And that success is why I didn't love it. I'm not a fan
of the 19th-century novel.

Reading the book felt like exercise to me: I would tell myself "Okay, you just
need to read for 30 minutes and then you can go about your day" like I was
training for a marathon I didn't particularly want to run in. But because I
was the one who suggested this book for my club, I had to get through it.

But there were things I enjoyed during the slog. The characters are excellent,
and Norrell particularly is very well done. While I at first found him boring
(and consequently one of the reasons the first volume is so hard to get
through), my opinion on him changed as he did. I was almost gleeful when it
looked like he was going to get his comeuppance, sad for him when he destroyed
his relationship with his only friend and fellow magician Strange, and happy
when he found some redemption with Strange when they were cursed together.

I also enjoyed how this book incorporates motifs from folklore, especially
[the power of names][true_names]. In stories like
[Rumpelstiltskin][rumpelstiltskin], magical helpers have power over people
until their names are learned. The Gentleman with the Thistledown Hair is
exactly this type of being: Norrell summons him to resurrect Lady Pole, he
never gives his name, and we never learn it.[^atu]

[true_names]: https://en.wikipedia.org/wiki/True_name#Folklore_and_literature
[rumpelstiltskin]: https://en.wikipedia.org/wiki/Rumpelstiltskin

[^atu]:
    It is such a common motif it gets an [Aarne--Thompson--Uther
    Index][atu_wiki] entry: "ATU 500: _The Name of the Supernatural Helper_".

[atu_wiki]: https://en.wikipedia.org/wiki/Aarne%E2%80%93Thompson%E2%80%93Uther_Index

Magic in this book is very precise about names. Strange is cursed into
darkness, but because the curse is directed at "the English Magician" instead
of his true name, it snares Norrell too once he gets close. Similarly, Strange
and Norrell attempt to locate the Raven King, John Uskglass, by referring to
him as "the nameless slave", but find Stephen Black, the former slave and now
servant of Sir Walter Pole. Uskglass and Black are paired in more ways than
their lack of name. Neither was christened correctly, and that is why both are
kidnapped by fairies and made servants (another idea from folklore). Both
become human kings in the land of Faerie. And both cross the many boundaries
that {{ the_authors_lastname }} explores in this book: Uskglass between the
world and Faerie, and Black between servant and gentry. Black goes a step
further: when offered his true name he refuses it.

{{ this_book }} reminded me of a few other works. The power of names features
in {{ le_guins_lastname }} {{ wizard_of_earthsea }} and in {{ arthur_clarkes
}} {{ nine_billion_names }}. The way magic prevents things from being
perceived or remembered, such as the cat that still visits Strange's house
even though no one else can find it, or how Mr. Segundus can't remember the
details of his visit to Hurtfew Abbey, is similar to antimemes from {{ qntms
}} {{ antimemetics }}.[^taboo] When Norrell explains that magicians are always
tempted to put their power into rings, which are inevitably lost, it's a
subtle nod to {{ tolkiens_lastname }} {{ the_lord_of_the_rings }}. The
threatening forest, where the trees are almost more dangerous than the
inhabitants, is like the Wild Wood in {{ grahames_lastname }} {{
the_wind_in_the_willows }}; and so is the structure of loose episodes
connected together. {{ the_authors_lastname_possessive }} almost complete lack
of magical rules is the opposite of {{ sandersons_lastname }} magic system in
{{ mistborn }} and others. The Regency social novel format plus fantastical
elements reminded me of {{ grahame_smiths_lastname }} {{ pride_and_zombies }},
based on {{ austens_lastname }} {{ pride_and_prejudice }}. The King's Roads
taking the form of a giant, dilapidated house with canals and bridges is
similar to {{ the_authors_lastname_possessive }} own {{ piranesi }}.

[^taboo]:
    Another story from the SCP universe, {{ taboo_link }}, has a great take on
    the land of Faerie and the power of names.

<!-- This comes out of nowhere with the boundaries... -->

{{ the_author }} used this book to explore boundaries: northern and southern
England, gentry and servants, England and Europe, the world and Faerie,
Norrell's books and Strange's experiments. But as an American reader, I found
the British comparisons fell flat. There is a lot that I liked in this
book---the characters, the motifs---but in the end it isn't for me. It's too
long, too slow, too meandering; perhaps it's too British. I'll be back,
though: I've heard great things about {{ piranesi }}, and thankfully it is a
lot shorter.
