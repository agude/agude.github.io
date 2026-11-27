# frozen_string_literal: true

require_relative '../../../test_helper'
require_relative '../../../../_plugins/src/content/posts/category_cards'

# Tests the two output formats for a category's cards.
class TestCategoryCards < Minitest::Test
  def setup
    @site = create_site
    @posts = [
      create_doc({ 'title' => 'First Article', 'description' => 'First description.' }, '/blog/first/'),
      create_doc({ 'title' => 'Second Article' }, '/blog/second/'),
    ]
  end

  def test_html_renders_the_single_card_renderer_in_post_order
    output = render(@posts, :html)
    grid = Nokogiri::HTML5.fragment(output).at_css('ul.card-grid')

    assert_equal ['First Article', 'Second Article'], grid.css('li strong').map(&:text)
    assert_includes grid.text, 'First description.'
  end

  def test_markdown_renders_title_only_links_in_post_order
    assert_equal "- [First Article](/blog/first/)\n- [Second Article](/blog/second/)", render(@posts, :markdown)
  end

  def test_empty_posts_render_nothing_in_either_mode
    assert_empty render([], :html)
    assert_empty render([], :markdown)
  end

  private

  def render(posts, mode)
    context = create_context({}, { site: @site, render_mode: mode })
    Jekyll::Posts::CategoryCards.render(posts, context)
  end
end
