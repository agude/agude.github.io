# frozen_string_literal: true

require 'cgi'
require 'jekyll'
require 'liquid'
require_relative 'category_cards'
require_relative 'post_list_utils'

module Jekyll
  module Posts
    # Builds the topic index's table of contents and sections from the same posts.
    # Tested by: _tests/src/content/markdown_output/test_markdown_output_includes.rb
    module TopicIndexFilter
      def topic_index(categories)
        markdown = @context.registers[:render_mode] == :markdown
        entries = []
        sections = PostListUtils.topics_with_posts(categories).map do |name, posts|
          slug = Jekyll::Utils.slugify(name)
          entry, heading = if markdown
                             markdown_topic(name, slug, posts.size)
                           else
                             html_topic(name, slug, posts.size)
                           end
          entries << entry
          "#{heading}\n#{CategoryCards.render(posts, @context)}"
        end
        contents = markdown ? entries.join("\n\n") : "<ul>\n#{entries.join("\n")}\n</ul>"
        { 'contents' => contents, 'sections' => sections }
      end

      private

      def markdown_topic(name, slug, count)
        ["- [##{name} (#{count})](##{slug})", "### [##{name}](/topics/#{slug}/) {##{slug}}"]
      end

      def html_topic(name, slug, count)
        label = %(<span class="post-tag">##{CGI.escapeHTML(name)}</span>)
        entry = %(<li><a href="##{slug}">#{label} (#{count})</a></li>)
        heading = %(<h3 id="#{slug}"><a href="/topics/#{slug}/">#{label}</a></h3>)
        [entry, heading]
      end
    end
  end
end

Liquid::Template.register_filter(Jekyll::Posts::TopicIndexFilter)
