---
date: 2026-12-10 17:44:05 -0800
title: Hotshot
book_authors: Peter Watts
series: Sunflower Cycle
book_number: 2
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
is the second book in {% series_text page.series link=false %}.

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

In {{ this_book }}, {{ the_authors_lastname }} packs a lot of world building
into a few pages, just like he did in {{ the_colonel }}. And just like {{
the_colonel }}, this story serves more as an prologue than it's own work. It's
set in our solar system in the near future, where humanity has done
irreversible ecological damage and Earth is dying. They decide the best path
forward is to send out a series of massive asteroid ships to build wormhole
gates, allowing whatever is left of humanity to follow in the far future. The
ships are crewed by both an AI and by humans tailored for the mission.

The reason they need a human crew at all is they can't make the AI too smart
without it becoming unpredictable. This follows the same rules {{
the_authors_lastname }} set up in {{ firefall }}: Smarter minds completely
out-predict dumber ones, and consciousness is a hindrance. But humans are
predictable; a million years of evolution has made them little more than
biological machines. And that is the main idea {{ this_book }} builds around:
what is free will when your neurons fire deterministicly? And worse, when you
were genetically engineered from before your birth to _want_ to go on the
mission?

Sunday Ahzmundin has been raised from birth for the mission, but is constantly
told she can quit at anytime. She tries to prove it to herself by scrambling
her neurons in the suns magnetic field, which should allow her neurons to fire
of their own accord instead of in response to stimuli via a
quantum-technobabble process. Instead, it gives her access to her unconscious
mind for a few hours, allowing her to understand all the secrets her superiors
kept from her just by the looks on their faces. It's the {{ firefall }}
consciousness rules all over again.
