---
title: "Book Reviews: By Rating"
short_title: Rating
layout: page
permalink: /books/by-rating/
book_topbar_include: true
description: >
  Alexander Gude's (short) book reviews, grouped by rating and ranked within
  each group.
redirect_from: /books/ranked/
ranked_list:
  # 5 Stars
  - Disco Elysium
  - Echopraxia
  - Blindsight
  - A Fire Upon The Deep
  - Surface Detail
  - Use of Weapons
  - Look to Windward
  - The Player of Games
  - Hyperion
  - Inversions
  - The Hydrogen Sonata
  - Neuromancer
  - Count Zero
  - Mona Lisa Overdrive
  - The Colonel
  - The Fall of Hyperion
  - The Triumphant
  - A Mote in Shadow
  - I Sexually Identify as an Attack Helicopter
  - There Is No Antimemetics Division
  # 4 Stars
  - A Memory Called Empire
  - The Algebraist
  - Artificial Condition
  - Network Effect
  - The Tainted Cup
  - Exit Strategy
  - Explorers on the Moon
  - Snow Crash
  - "Childhood's End"
  - Excession
  - Roadside Picnic
  - Hotshot
  - A Desolation Called Peace
  - Salamandastron
  - Mattimeo
  - Serpent Valley
  - The Sword of the Lictor
  - The Citadel of the Autarch
  - The Shadow of the Torturer
  - The Event
  - The Wind in the Willows
  - A Canticle for Leibowitz
  - Destination Moon
  - "Dragon's Egg"
  - The Freeze-Frame Revolution
  - Wild Seed
  - The Unconquerable
  - Burning Chrome
  - The Short Victorious War
  - "Pandora's Star"
  - Judas Unchained
  - Metropolitan
  # 3 Stars
  - Eater
  - Night Without Stars
  - Field of Dishonor
  - On Basilisk Station
  - Platform Decay
  - Fugitive Telemetry
  - Rogue Protocol
  - The Honor of the Queen
  - Starquake
  - The Abyss Beyond Dreams
  - The Dreaming Void
  - Redwall
  - The Rise of Endymion
  - Endymion
  - Grand Melee
  - Patternmaster
  - Valuable Humans in Transit and Other Stories
  - Dog Soldier
  - A Trade of Blood
  - Honor of the Regiment
  - Mariel of Redwall
  - We Are Legion (We Are Bob)
  - A Drop of Corruption
  - All Systems Red
  - Mossflower
  - Matter
  - The Claw of the Conciliator
  - Not Till We Are Lost
  - For We Are Many
  - Sunstone Imperative
  - Ymir
  - All These Worlds
  - Last Stand
  - "Home: Habitat, Range, Niche, Territory"
  - Stories of Your Life and Others
  - The Moon Is a Harsh Mistress
  - The Left Hand of Darkness
  - The War of the Worlds
  - System Collapse
  - Fahrenheit 451
  - The Darfsteller
  - Rogue Bolo
  - The Last Policeman
  - The State of the Art
  - The Blue Lotus
  - The Nameless City
  - "Flatland: A Romance of Many Dimensions"
  - "Bolo: Annals of the Dinochrome Brigade"
  # 2 Stars
  - There Is No Antimemetics Division (Original Edition)
  - Red Rising
  - Monday Begins on Saturday
  - This Is How You Lose the Time War
  - Gateway
  - The Temporal Void
  - The Evolutionary Void
  - Chevalier
  - City on Fire
  - Mission of Gravity
  - Martin the Warrior
  - The Fractal Prince
  - "The Dragon's Banker"
  - "Heaven's River"
  - Accelerando
  - "Gun, with Occasional Music"
  - "Clay's Ark"
  - Cigars of the Pharaoh
  - Flowers for Algernon
  - "Jonathan Strange & Mr Norrell"
  - Close to Critical
  - Star Light
  - The Causal Angel
  - Consider Phlebas
  - Countdown City
  - World of Trouble
  - The Sirens of Titan
  # 1 Stars
  - The Urth of the New Sun
  - Ubik
  - Stand on Zanzibar
  - Lords of Uncreation
  - Eyes of the Void
  - Shards of Earth
  - The Quantum Thief
  - Mind of My Mind
  - House of Suns
  - Tintin in the Congo
  - The Three-Body Problem
---

Below you'll find short reviews of the books I've read.

{% include books_topbar.html %}

{% comment %}
Display books grouped by rating, using the order defined in page.ranked_list.
The tag also validates the list's monotonicity and book existence in
non-production environments, halting the build on error.
{% endcomment %}

{% display_ranked_books page.ranked_list %}
