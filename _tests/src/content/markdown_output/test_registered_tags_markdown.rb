# frozen_string_literal: true

require_relative '../../../test_helper'

# Renders every registered plugin tag in Markdown mode. The site publishes a
# Markdown copy of its pages, so a tag that ignores render_mode puts HTML in it.
class TestRegisteredTagsMarkdown < Minitest::Test
  PLUGINS_ROOT = File.expand_path('../../../../_plugins/src', __dir__)
  HTML_MARKUP = %r{<[a-z/!]}i

  # test_helper.rb loads a fixed list of tags. Load every plugin file, as Jekyll
  # does, so a new tag is checked without being added to that list.
  Dir.glob(File.join(PLUGINS_ROOT, '**', '*.rb')).each { |path| require path }

  # Tag name => [template, Markdown the output must contain]. The expected text
  # comes from the tag's normal output, so a tag that renders nothing fails.
  CASES = {
    'article_card_lookup' => ['{% article_card_lookup url="/blog/post.html" %}', '- [Example Post](/blog/post.html)'],
    'author_link' => ['{% author_link "Jane Doe" %}', '[Jane Doe](/authors/jane.html)'],
    'book_card_lookup' => ['{% book_card_lookup "Example Book" %}', '- [_Example Book_](/books/example.html)'],
    'book_link' => ['{% book_link "Example Book" %}', '[_Example Book_](/books/example.html)'],
    'citation' => ['{% citation author_last="Doe" work_title="Work" %}', 'Doe'],
    'citedquote' => ['{% citedquote author_last="Doe" %}Quoted text{% endcitedquote %}', '> Quoted text'],
    'display_category_posts' => ['{% display_category_posts topic="Tech" %}', '- [Example Post](/blog/post.html)'],
    'display_ranked_books' => ['{% display_ranked_books page.ranked_list %}', '- [_Example Book_](/books/example.html)'],
    'front_page_feed' => ['{% front_page_feed %}', '- [Example Post](/blog/post.html)'],
    'game_title' => ['{% game_title "Example Game" %}', '_Example Game_'],
    'movie_title' => ['{% movie_title "Example Movie" %}', '_Example Movie_'],
    'rating_stars' => ['{% rating_stars 4 %}', '★★★★☆'],
    'render_article_card' => ['{% render_article_card post %}', '- [Example Post](/blog/post.html)'],
    'render_book_awards' => ['{% render_book_awards %}', '[Hugo](/books/by-award/#hugo-award)'],
    'resume_experience' => [
      '{% resume_experience company="Acme" location="Remote" position="Engineer" dates="2020--2023" %}',
      '### Acme',
    ],
    'resume_skills' => ['{% resume_skills languages="Ruby" tools="git" %}', '- **Languages**: Ruby'],
    'series_link' => ['{% series_link "Example Saga" %}', '[_Example Saga_](/series/example.html)'],
    'series_text' => ['{% series_text "Example Saga" %}', '[_Example Saga_](/series/example.html)'],
    'short_story_link' => ['{% short_story_link "Example Story" %}', '(/books/example.html#example-story)'],
    'short_story_title' => ['{% short_story_title "Example Story" %}', '_Example Story_ {#example-story}'],
    'subtitle' => ['{% subtitle "Staff Engineer" %}', '**Staff Engineer**'],
    'tv_show_title' => ['{% tv_show_title "Example Show" %}', '_Example Show_'],
    'units' => ['{% units number="50" unit="kg" %}', '50 kg'],
  }.freeze

  # Tag name => why its output never reaches a Markdown page.
  EXEMPT = {
    'book_backlinks' => 'Layout tag; MarkdownOutputAssembler builds this footer section.',
    'display_authors' => 'Layout tag; MarkdownOutputAssembler builds the author links.',
    'display_previous_reviews' => 'Layout tag; MarkdownOutputAssembler builds this footer section.',
    'display_ranked_by_backlinks' => 'Used only on test.md, which sets markdown_output: false.',
    'display_unreviewed_mentions' => 'Used only on test.md, which sets markdown_output: false.',
    'llms_txt_index' => 'Used only in llms.txt, which is not a Markdown page.',
    'related_books' => 'Layout tag; MarkdownOutputAssembler builds this footer section.',
    'related_posts' => 'Layout tag; MarkdownOutputAssembler builds this footer section.',
  }.freeze

  def setup
    @book = create_doc(
      {
        'title' => 'Example Book',
        'date' => Time.utc(2024, 1),
        'book_authors' => ['Jane Doe'],
        'series' => 'Example Saga',
        'book_number' => 1,
        'rating' => 4,
        'awards' => ['Hugo'],
        'is_anthology' => true,
      },
      '/books/example.html',
      '## {% short_story_title "Example Story" %}',
    )
    @post = create_doc(
      { 'title' => 'Example Post', 'date' => Time.utc(2024, 2), 'categories' => ['Tech'] },
      '/blog/post.html',
    )
    pages = [
      create_doc({ 'title' => 'Jane Doe', 'layout' => 'author_page' }, '/authors/jane.html'),
      create_doc({ 'title' => 'Example Saga', 'layout' => 'series_page' }, '/series/example.html'),
    ]
    @site = create_site({}, { 'books' => [@book] }, pages, [@post], { 'Tech' => [@post] })
  end

  CASES.each do |tag_name, (template, expected)|
    define_method("test_#{tag_name}_emits_markdown_without_html") do
      output = render(template, page_for(tag_name))

      assert_includes output, expected
      refute_match HTML_MARKUP, output
    end
  end

  def test_every_registered_tag_has_a_case_or_an_exemption
    # test_display_book_lists_tag.rb checks the exact Markdown of every book list.
    book_lists = Jekyll::Books::Tags::DisplayBookListsTag::LISTS.keys

    assert_equal (CASES.keys + EXEMPT.keys + book_lists).sort, registered_plugin_tags.sort
  end

  private

  def registered_plugin_tags
    Liquid::Template.tags.filter_map do |name, _|
      source_path, = Object.const_source_location(Liquid::Template.tags[name].name.to_s)
      name if source_path&.start_with?("#{PLUGINS_ROOT}/")
    end
  end

  # Awards describe the page they appear on; every other tag renders elsewhere.
  def page_for(tag_name)
    tag_name == 'render_book_awards' ? @book : create_doc({}, '/current.html')
  end

  def render(template, page)
    variables = { 'post' => @post, 'page' => { 'ranked_list' => ['Example Book'] } }
    context = create_context(variables, { site: @site, page: page, render_mode: :markdown })
    Jekyll.stub(:logger, silent_logger) { Liquid::Template.parse(template).render!(context) }
  end
end
