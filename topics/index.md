---
layout: page-not-on-sidebar
title: Topics
hide_lead_image: True
description: >
  Alex Gude's writings organized by topic.
---

I write on a variety of topics, which can be found below. Click a topic to see
all my articles on it.

{% assign topic_index = site.categories | topic_index %}

{{ topic_index.contents }}

## Individual Topics

{% for section in topic_index.sections %}
{{ section }}
{% endfor %}
