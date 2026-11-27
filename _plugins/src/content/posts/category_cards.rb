# frozen_string_literal: true

require_relative 'article_card_renderer'
require_relative '../card_grid'
require_relative '../../ui/cards/markdown_card_utils'

module Jekyll
  module Posts
    # Formats category post lists as card grids in HTML or title-only links in Markdown.
    module CategoryCards
      def self.render(posts, context)
        return render_markdown(posts) if context.registers[:render_mode] == :markdown

        render_html(posts, context)
      end

      def self.render_html(posts, context)
        Jekyll::Content::CardGrid.render(posts) { |post| "#{ArticleCardRenderer.render(post, context)}\n" }
      end

      def self.render_markdown(posts)
        posts.map do |post|
          Jekyll::UI::Cards::MarkdownCardUtils.render_card_md({ title: post.data['title'], url: post.url })
        end.join("\n")
      end
    end
  end
end
