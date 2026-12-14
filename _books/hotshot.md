---
date: 2026-12-10 17:44:05 -0800
title: Hotshot
book_authors: Peter Watts
series: Sunflower Cycle
book_number: 1
is_anthology: false
rating: 4
image: /books/covers/reach_for_infinity_cover.jpg
wikidata_qid: Q140810021
isbn: null
date_published: 2014-05-27
same_as_urls:
  - "https://www.goodreads.com/book/show/41146987"
  - "https://www.isfdb.org/cgi-bin/title.cgi?1735193"
  - "https://app.thestorygraph.com/books/78dd3d23-16a6-430b-bc4a-fb6eafb210dc"
---

{% book_link page.title %}, by {% author_link page.book_authors link=false %},
is the first book in {% series_text page.series link=false %}. It follows
Sunday Ahzmundin, a teenager genetically engineered to crew one of the
wormhole construction ships humanity is launching as a last-ditch effort to
escape a dying Earth.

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

{% capture firefall %}{% series_link "Firefall" %}{% endcapture %}
{% capture blindsight %}{% book_link "Blindsight" %}{% endcapture %}
{% capture the_colonel %}{% book_link "The Colonel" %}{% endcapture %}
{% capture echopraxia %}{% book_link "Echopraxia" %}{% endcapture %}

{% capture the_island %}{% book_link "The Island" %}{% endcapture %}
{% capture giants %}{% book_link "Giants" %}{% endcapture %}
{% capture the_freeze_frame_revolution %}{% book_link "The Freeze-Frame Revolution" %}{% endcapture %}
{% capture hitchhiker %}{% book_link "Hitchhiker" %}{% endcapture %}

{% capture rifters %}{% series_link "Rifters" %}{% endcapture %}
{% capture starfish %}{% book_link "Starfish" %}{% endcapture %}
{% capture maelstrom %}{% book_link "Maelstrom" %}{% endcapture %}
{% capture behemoth %}{% book_link "Behemoth" %}{% endcapture %}
{% capture beyond_the_rift %}{% book_link "Beyond the Rift" %}{% endcapture %}

{% capture fall %}{% author_link "Isabel Fall" %}{% endcapture %}
{% capture falls %}{% author_link "Isabel Fall" possessive %}{% endcapture %}
{% capture fall_lastname %}{% author_link "Isabel Fall" link_text="Fall" %}{% endcapture %}
{% capture falls_lastname %}{% author_link "Isabel Fall" link_text="Fall" possessive %}{% endcapture %}
{% capture attack_helicopter %}{% book_link "I Sexually Identify as an Attack Helicopter" %}{% endcapture %}

{% capture gibson %}{% author_link "William Gibson" %}{% endcapture %}
{% capture gibsons %}{% author_link "William Gibson" possessive %}{% endcapture %}
{% capture gibson_lastname %}{% author_link "William Gibson" link_text="Gibson" %}{% endcapture %}
{% capture gibsons_lastname %}{% author_link "William Gibson" link_text="Gibson" possessive %}{% endcapture %}
{% capture sprawl %}{% series_link "Sprawl" %}{% endcapture %}
{% capture neuromancer %}{% book_link "Neuromancer" %}{% endcapture %}
{% capture count_zero %}{% book_link "Count Zero" %}{% endcapture %}

{% capture wells %}{% author_link "Martha Wells" %}{% endcapture %}
{% capture wellss %}{% author_link "Martha Wells" possessive %}{% endcapture %}
{% capture wells_lastname %}{% author_link "Martha Wells" link_text="Wells" %}{% endcapture %}
{% capture wellss_lastname %}{% author_link "Martha Wells" link_text="Wells" possessive %}{% endcapture %}
{% capture the_murderbot_diaries %}{% series_link "The Murderbot Diaries" %}{% endcapture %}
{% capture all_systems_red %}{% book_link "All Systems Red" %}{% endcapture %}
{% capture artificial_condition %}{% book_link "Artificial Condition" %}{% endcapture %}

{% capture vinge %}{% author_link "Vernor Vinge" %}{% endcapture %}
{% capture vinges %}{% author_link "Vernor Vinge" possessive %}{% endcapture %}
{% capture vinge_lastname %}{% author_link "Vernor Vinge" link_text="Vinge" %}{% endcapture %}
{% capture vinges_lastname %}{% author_link "Vernor Vinge" link_text="Vinge" possessive %}{% endcapture %}
{% capture zones_of_thought %}{% series_link "Zones of Thought" %}{% endcapture %}
{% capture a_fire_upon_the_deep %}{% book_link "A Fire Upon The Deep" %}{% endcapture %}

{% capture butler %}{% author_link "Octavia E. Butler" %}{% endcapture %}
{% capture butlers %}{% author_link "Octavia E. Butler" possessive %}{% endcapture %}
{% capture butler_lastname %}{% author_link "Octavia E. Butler" link_text="Butler" %}{% endcapture %}
{% capture butlers_lastname %}{% author_link "Octavia E. Butler" link_text="Butler" possessive %}{% endcapture %}
{% capture patternist %}{% series_link "Patternist" %}{% endcapture %}
{% capture wild_seed %}{% book_link "Wild Seed" %}{% endcapture %}
{% capture mind_of_my_mind %}{% book_link "Mind of My Mind" %}{% endcapture %}

{% capture vonnegut %}{% author_link "Kurt Vonnegut" %}{% endcapture %}
{% capture vonneguts %}{% author_link "Kurt Vonnegut" possessive %}{% endcapture %}
{% capture vonnegut_lastname %}{% author_link "Kurt Vonnegut" link_text="Vonnegut" %}{% endcapture %}
{% capture vonneguts_lastname %}{% author_link "Kurt Vonnegut" link_text="Vonnegut" possessive %}{% endcapture %}
{% capture the_sirens_of_titan %}{% book_link "The Sirens of Titan" %}{% endcapture %}

{% capture chiang %}{% author_link "Ted Chiang" %}{% endcapture %}
{% capture chiangs %}{% author_link "Ted Chiang" possessive %}{% endcapture %}
{% capture chiang_lastname %}{% author_link "Ted Chiang" link_text="Chiang" %}{% endcapture %}
{% capture chiangs_lastname %}{% author_link "Ted Chiang" link_text="Chiang" possessive %}{% endcapture %}
{% capture stories_of_your_life_and_others %}{% book_link "Stories of Your Life and Others" %}{% endcapture %}
{% capture the_evolution_of_human_science %}{% short_story_link "The Evolution of Human Science" %}{% endcapture %}
{% capture story_of_your_life %}{% short_story_link "Story of Your Life" %}{% endcapture %}

{% capture banks %}{% author_link "Iain M. Banks" %}{% endcapture %}
{% capture bankss %}{% author_link "Iain M. Banks" possessive %}{% endcapture %}
{% capture banks_lastname %}{% author_link "Iain M. Banks" link_text="Banks" %}{% endcapture %}
{% capture bankss_lastname %}{% author_link "Iain M. Banks" link_text="Banks" possessive %}{% endcapture %}
{% capture culture %}{% series_link "Culture" %}{% endcapture %}
{% capture the_player_of_games %}{% book_link "The Player of Games" %}{% endcapture %}
{% capture use_of_weapons %}{% book_link "Use of Weapons" %}{% endcapture %}

{% capture keyes %}{% author_link "Daniel Keyes" %}{% endcapture %}
{% capture keyess %}{% author_link "Daniel Keyes" possessive %}{% endcapture %}
{% capture keyes_lastname %}{% author_link "Daniel Keyes" link_text="Keyes" %}{% endcapture %}
{% capture keyess_lastname %}{% author_link "Daniel Keyes" link_text="Keyes" possessive %}{% endcapture %}
{% capture flowers_for_algernon %}{% book_link "Flowers for Algernon" %}{% endcapture %}

{% capture stephenson %}{% author_link "Neal Stephenson" %}{% endcapture %}
{% capture stephensons %}{% author_link "Neal Stephenson" possessive %}{% endcapture %}
{% capture stephenson_lastname %}{% author_link "Neal Stephenson" link_text="Stephenson" %}{% endcapture %}
{% capture stephensons_lastname %}{% author_link "Neal Stephenson" link_text="Stephenson" possessive %}{% endcapture %}
{% capture snow_crash %}{% book_link "Snow Crash" %}{% endcapture %}

{% capture brunner %}{% author_link "John Brunner" %}{% endcapture %}
{% capture brunners %}{% author_link "John Brunner" possessive %}{% endcapture %}
{% capture brunner_lastname %}{% author_link "John Brunner" link_text="Brunner" %}{% endcapture %}
{% capture brunners_lastname %}{% author_link "John Brunner" link_text="Brunner" possessive %}{% endcapture %}
{% capture stand_on_zanzibar %}{% book_link "Stand on Zanzibar" %}{% endcapture %}

{% capture alex %}{% author_link "A. N. Alex" %}{% endcapture %}
{% capture alexs %}{% author_link "A. N. Alex" possessive %}{% endcapture %}
{% capture alex_lastname %}{% author_link "A. N. Alex" link_text="Alex" %}{% endcapture %}
{% capture alexs_lastname %}{% author_link "A. N. Alex" link_text="Alex" possessive %}{% endcapture %}
{% capture a_mote_in_shadow %}{% book_link "A Mote in Shadow" %}{% endcapture %}

{% capture taylor %}{% author_link "Dennis E. Taylor" %}{% endcapture %}
{% capture taylors %}{% author_link "Dennis E. Taylor" possessive %}{% endcapture %}
{% capture taylor_lastname %}{% author_link "Dennis E. Taylor" link_text="Taylor" %}{% endcapture %}
{% capture taylors_lastname %}{% author_link "Dennis E. Taylor" link_text="Taylor" possessive %}{% endcapture %}
{% capture bobiverse %}{% series_link "Bobiverse" %}{% endcapture %}
{% capture not_till_we_are_lost %}{% book_link "Not Till We Are Lost" %}{% endcapture %}

{% capture benford %}{% author_link "Gregory Benford" %}{% endcapture %}
{% capture benfords %}{% author_link "Gregory Benford" possessive %}{% endcapture %}
{% capture benford_lastname %}{% author_link "Gregory Benford" link_text="Benford" %}{% endcapture %}
{% capture benfords_lastname %}{% author_link "Gregory Benford" link_text="Benford" possessive %}{% endcapture %}
{% capture eater %}{% book_link "Eater" %}{% endcapture %}

{% capture cixin %}{% author_link "Liu Cixin" %}{% endcapture %}
{% capture cixins %}{% author_link "Liu Cixin" possessive %}{% endcapture %}
{% capture cixin_lastname %}{% author_link "Liu Cixin" link_text="Cixin" %}{% endcapture %}
{% capture cixins_lastname %}{% author_link "Liu Cixin" link_text="Cixin" possessive %}{% endcapture %}
{% capture remembrance_of_earth_s_past %}{% series_link "Remembrance of Earth's Past" %}{% endcapture %}
{% capture the_three_body_problem %}{% book_link "The Three-Body Problem" %}{% endcapture %}

{% capture strahan %}{% author_link "Jonathan Strahan" %}{% endcapture %}
{% capture strahans %}{% author_link "Jonathan Strahan" possessive %}{% endcapture %}
{% capture strahan_lastname %}{% author_link "Jonathan Strahan" link_text="Strahan" %}{% endcapture %}
{% capture strahans_lastname %}{% author_link "Jonathan Strahan" link_text="Strahan" possessive %}{% endcapture %}
{% capture reach_for_infinity %}{% book_link "Reach for Infinity" %}{% endcapture %}

In {{ this_book }}, {{ the_authors_lastname }} packs a lot of worldbuilding
into a few pages, just like he did in {{ the_colonel }}. And just like {{
the_colonel }}, this story serves more as a prologue than its own work. It's
set in our solar system in the near future, where humanity has done
irreversible ecological damage and Earth is dying. They decide their only hope
is to send out massive asteroid ships to build a web of wormhole gates to
allow the rest of humanity to follow in the far future. Each ship is crewed by
an AI and thousands of humans genetically engineered for the mission since
birth. Sunday Ahzmundin is one of these crew members.

The theme {{ the_authors_lastname }} explores in {{ this_book }} is free will.
Sunday has been told "it has to be your choice" to go, but she sees the
contradiction. Her neurons---like everyone's!---only fire in response to
stimuli. How can that be said to be a choice? And worse, she was genetically
engineered to _want_ to go. In an effort to prove that she can quit, she goes
on a trip deep into the Sun's magnetic field, which should produce a
quantum-technobabble effect that lets her neurons fire of their own accord,
but instead gives her access to her unconscious mind. With it she can see the
secrets written on the faces of her superiors, and realizes the universe is in
fact a strict, deterministic straitjacket.

{{ the_authors_lastname }} explored similar ideas in {{ firefall }}: that a
smarter mind can always out-think a lesser one, that consciousness slows down
our thinking. In {{ this_book }}, the only reason they need a human crew is
they know if they make too smart an AI it will be unpredictable. Humans,
through their millions of years of evolution, are predictable biological
machines, just as Sunday worries she is. And just like {{ blindsight }}, when
she gains access to her subconscious she is able to out-think everyone.

Free will is a subject that comes up in a few other books I've read. In {{
vonneguts_lastname }} {{ the_sirens_of_titan }}, it's entirely an illusion
with the whole human race set in motion to solve one alien's problem. {{
chiangs_lastname }} {{ story_of_your_life }} depicts a universe that is
completely deterministic, and how the people "choose" to go along with it. {{
bankss_lastname }} {{ the_player_of_games }} and {{ use_of_weapons }} focus on
agency, with characters that appear to be making free choices but who are
actually set in motion by the Minds. And of course, {{
the_authors_lastname_possessive }} own {{ echopraxia }} looks at how humans
are easily controlled by their transhuman rivals.

{{ this_book }} was a fun, fast introduction to the {{ this_series }}
universe. I'm jumping right into the next one, {{ the_freeze_frame_revolution
}}. Look for that review soon!
