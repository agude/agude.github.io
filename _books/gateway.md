---
date: 2026-12-22 18:15:14 -0800
title: Gateway
book_authors: Frederik Pohl
series: Heechee Saga
book_number: 1
is_anthology: false
rating: 2
image: /books/covers/gateway.jpg
wikidata_qid: Q651682
isbn: "978-0-345-31859-6"
date_published: 1977-04
awards:
  - hugo
  - locus
  - nebula
same_as_urls:
  - "https://en.wikipedia.org/wiki/Gateway_%28novel%29"
  - "https://www.goodreads.com/work/editions/1668837"
  - "https://openlibrary.org/works/OL10587218W"
  - "https://www.isfdb.org/cgi-bin/title.cgi?1884"
  - "https://www.britannica.com/topic/Gateway-novel-by-Pohl"
  - "https://www.librarything.com/work/17643"
  - "https://www.google.com/search?kgmid=/m/09__nf"
---

{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is the first book in {% series_text page.series link=false %}. It's about
Robinette Broadhead, a food-shale miner who wins the lottery and escapes to
the orbiting alien "Gateway" base where prospectors risk their lives piloting
alien spaceships, hoping to find lost technology and strike it rich.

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

{% capture gibson %}{% author_link "William Gibson" %}{% endcapture %}
{% capture gibsons %}{% author_link "William Gibson" possessive %}{% endcapture %}
{% capture gibson_lastname %}{% author_link "William Gibson" link_text="Gibson" %}{% endcapture %}
{% capture gibsons_lastname %}{% author_link "William Gibson" link_text="Gibson" possessive %}{% endcapture %}
{% capture sprawl %}{% series_link "Sprawl" %}{% endcapture %}
{% capture burning_chrome %}{% book_link "Burning Chrome" %}{% endcapture %}
{% capture hinterlands %}{% short_story_link "Hinterlands" %}{% endcapture %}

{% capture brunner %}{% author_link "John Brunner" %}{% endcapture %}
{% capture brunners %}{% author_link "John Brunner" possessive %}{% endcapture %}
{% capture brunner_lastname %}{% author_link "John Brunner" link_text="Brunner" %}{% endcapture %}
{% capture brunners_lastname %}{% author_link "John Brunner" link_text="Brunner" possessive %}{% endcapture %}
{% capture stand_on_zanzibar %}{% book_link "Stand on Zanzibar" %}{% endcapture %}

{% capture arkady_strugatsky %}{% author_link "Arkady Strugatsky" %}{% endcapture %}
{% capture arkady_strugatskys %}{% author_link "Arkady Strugatsky" possessive %}{% endcapture %}
{% capture arkady_strugatsky_lastname %}{% author_link "Arkady Strugatsky" link_text="Strugatsky" %}{% endcapture %}
{% capture arkady_strugatskys_lastname %}{% author_link "Arkady Strugatsky" link_text="Strugatsky" possessive %}{% endcapture %}
{% capture boris_strugatsky %}{% author_link "Boris Strugatsky" %}{% endcapture %}
{% capture boris_strugatskys %}{% author_link "Boris Strugatsky" possessive %}{% endcapture %}
{% capture boris_strugatsky_lastname %}{% author_link "Boris Strugatsky" link_text="Strugatsky" %}{% endcapture %}
{% capture boris_strugatskys_lastname %}{% author_link "Boris Strugatsky" link_text="Strugatsky" possessive %}{% endcapture %}
{% capture arkady_and_boris_strugatsky %}{% author_link "Arkady Strugatsky" link_text="Arkady" %} and {% author_link "Boris Strugatsky" %}{% endcapture %}
{% capture arkady_and_boris_strugatskys %}{% author_link "Arkady Strugatsky" link_text="Arkady" %} and {% author_link "Boris Strugatsky" possessive %}{% endcapture %}
{% capture roadside_picnic %}{% book_link "Roadside Picnic" %}{% endcapture %}

{% capture wells %}{% author_link "Martha Wells" %}{% endcapture %}
{% capture wellss %}{% author_link "Martha Wells" possessive %}{% endcapture %}
{% capture wells_lastname %}{% author_link "Martha Wells" link_text="Wells" %}{% endcapture %}
{% capture wellss_lastname %}{% author_link "Martha Wells" link_text="Wells" possessive %}{% endcapture %}
{% capture the_murderbot_diaries %}{% series_link "The Murderbot Diaries" %}{% endcapture %}

{% capture susanna_clarke %}{% author_link "Susanna Clarke" %}{% endcapture %}
{% capture susanna_clarkes %}{% author_link "Susanna Clarke" possessive %}{% endcapture %}
{% capture susanna_clarke_lastname %}{% author_link "Susanna Clarke" link_text="Clarke" %}{% endcapture %}
{% capture susanna_clarkes_lastname %}{% author_link "Susanna Clarke" link_text="Clarke" possessive %}{% endcapture %}
{% capture jonathan_strange_mr_norrell %}{% book_link "Jonathan Strange & Mr Norrell" %}{% endcapture %}

{% capture arthur_clarke %}{% author_link "Arthur C. Clarke" %}{% endcapture %}
{% capture arthur_clarkes %}{% author_link "Arthur C. Clarke" possessive %}{% endcapture %}
{% capture arthur_clarke_lastname %}{% author_link "Arthur C. Clarke" link_text="Clarke" %}{% endcapture %}
{% capture arthur_clarkes_lastname %}{% author_link "Arthur C. Clarke" link_text="Clarke" possessive %}{% endcapture %}
{% capture rendezvous_with_rama %}{% book_link "Rendezvous with Rama" %}{% endcapture %}
{% capture space_odyssey %}{% book_link "2001: A Space Odyssey" %}{% endcapture %}

{% capture homer %}{% author_link "Homer" %}{% endcapture %}
{% capture homers %}{% author_link "Homer" possessive %}{% endcapture %}
{% capture homer_lastname %}{% author_link "Homer" link_text="Homer" %}{% endcapture %}
{% capture homers_lastname %}{% author_link "Homer" link_text="Homer" possessive %}{% endcapture %}
{% capture the_odyssey %}{% book_link "The Odyssey" %}{% endcapture %}

{% capture one_thousand_and_one_nights %}{% book_link "One Thousand and One Nights" %}{% endcapture %}

{% capture asimov %}{% author_link "Isaac Asimov" %}{% endcapture %}
{% capture asimovs %}{% author_link "Isaac Asimov" possessive %}{% endcapture %}
{% capture asimov_lastname %}{% author_link "Isaac Asimov" link_text="Asimov" %}{% endcapture %}
{% capture asimovs_lastname %}{% author_link "Isaac Asimov" link_text="Asimov" possessive %}{% endcapture %}

{% capture delany %}{% author_link "Samuel R. Delany" %}{% endcapture %}
{% capture delanys %}{% author_link "Samuel R. Delany" possessive %}{% endcapture %}
{% capture delany_lastname %}{% author_link "Samuel R. Delany" link_text="Delany" %}{% endcapture %}
{% capture delanys_lastname %}{% author_link "Samuel R. Delany" link_text="Delany" possessive %}{% endcapture %}
{% capture dhalgren %}{% book_link "Dhalgren" %}{% endcapture %}

{% capture russ %}{% author_link "Joanna Russ" %}{% endcapture %}
{% capture russs %}{% author_link "Joanna Russ" possessive %}{% endcapture %}
{% capture russ_lastname %}{% author_link "Joanna Russ" link_text="Russ" %}{% endcapture %}
{% capture russs_lastname %}{% author_link "Joanna Russ" link_text="Russ" possessive %}{% endcapture %}
{% capture the_female_man %}{% book_link "The Female Man" %}{% endcapture %}

I was looking for a great book to close out a mediocre reading year and {{
this_book }} seemed perfect: it won every major science fiction award and its
concept is similar to two stories I loved---{{ gibsons_lastname }} {{
hinterlands }} and {{ arkady_and_boris_strugatskys }} {{ roadside_picnic }}.
And while the book has a lot of interesting elements---including how it mixes
golden-age pulp and 70s new wave while presaging modern science fiction---it
wasn't for me.

{{ the_author }} shaped 1940s and 50s sci-fi. He was {{ asimovs_lastname }}
literary agent, he was the editor of several science fiction magazines, and he
wrote dozens of works under pseudonyms. So of course he brings the feeling of
that era directly into {{ this_book }}. The story is told via a simple,
first-person narrative where Robin explains what he's thinking and how things
work. Things are human scale, with the planets of the solar system like a
large wild-west frontier. Analog tech is everywhere, even in the
hyper-advanced alien ships. There is a _legibility_ to the universe, the
promise that given enough time humanity could figure everything out. But {{
the_authors_lastname }} _also_ helped define the later new wave movement,
including acquiring {{ delanys_lastname }} {{ dhalgren }} and {{
russs_lastname }} {{ the_female_man }} for Bantam Books. He brings those ideas
into {{ this_book }} with its focus on Robin's psychology, on breaking taboos
around drugs and sex, and interjecting in-world media into the text (just like
{{ brunners_lastname }} {{ stand_on_zanzibar }}).

The novel is full of broken people, physically or mentally, and even though
they try no one is able to fix themselves. Well, except perhaps for Robin, who
spends half the book talking to his robot therapist whom he nicknames Sigfrid
von Shrink. That dual focus on space and the frontier, but also on mental
health and therapy, feels like a proto-modern novel, almost as if {{
the_authors_lastname }} was trying to write {{ wellss_lastname }} {{
the_murderbot_diaries }} 40 years early. <!-- Needs more, maybe about the
people (Shicky maybe?). And the queer members. -->

It's impossible not to compare this book to {{ gibsons_lastname }} {{
hinterlands }}, which also follows astronauts taking trips through an
incomprehensible alien system and coming back with life-changing technology.
{{ gibsons_lastname }} story is more successful because it takes {{
the_authors_lastname_possessive }} ideas and turns each one up to 11. In {{
hinterlands }}, the passage exposes the people to some undescribed cosmic
horror that leads them to suicide, and the technology they bring back doesn't
make them rich but changes civilization. Focusing the story on the people who
care for the astronauts and keeping the trips themselves completely in the
background allows space for dread and awe to creep in. The universe is
inscrutable, there are things no human could ever understand. {{
the_authors_lastname }} is never able to build the required tension that comes
naturally to {{ gibson_lastname }}.

In the end what really held this book back was Robin. He's an asshole, and not
just because of the PTSD. Beyond that, he kept refusing the adventure,
constantly---rightfully!---terrified of prospecting missions. I think, as the
author, you either need to make the missions mysterious and leave the horror
to the reader, like {{ gibson_lastname }}, or you have to make them the driver
of the story. Instead, they're mostly just in the background, except when
Robin finally relents and then they're just boring. It's the same problem I
had with the first third of {{ susanna_clarkes }} {{
jonathan_strange_mr_norrell }}, where the main character doesn't want to
participate in the story.

This book reminded me of a few others. The dome over New York City is similar
to the dome in {{ gibsons_lastname }} {{ sprawl }} series. The exploring an
alien object reminded me of {{ arthur_clarkes }} {{ rendezvous_with_rama }}.
And the dangerous voyages where crew members die horrifically is a little like
{{ homers }} {{ the_odyssey }} or {{ one_thousand_and_one_nights }}, _if_
Odysseus or Sinbad had gone to therapy afterward.

{{ this_book }} didn't give me the ending to the year I was hoping for. So I'm
going to cram one last book in, {{ arthur_clarkes }} {{ space_odyssey }}, and
hope to end the year with a bang!
