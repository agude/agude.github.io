# frozen_string_literal: true

require 'test_helper'
require 'src/infrastructure/heading_id_validator'

# Verifies that validation preserves HTML and protects existing fragments.
class TestHeadingIdValidator < Minitest::Test
  def validate(html, layout_ids = [])
    Liquid::Template.parse('{{ html | validate_heading_ids: layout_ids }}').render!(
      { 'html' => html, 'layout_ids' => layout_ids }, registers: { page: { 'path' => 'headings.md' } },
    )
  end

  def test_reserves_explicit_ids_before_and_after_generated_headings
    ['<div id="intro"></div><h2>Intro</h2>', '<h2>Intro</h2><div id="intro"></div>'].each do |html|
      error = assert_raises(Jekyll::Errors::FatalException) { validate(html) }
      assert_includes error.message, "generated heading ID 'intro'"
      assert_includes error.message, 'headings.md'
    end
  end

  def test_reserves_layout_ids
    assert_raises(Jekyll::Errors::FatalException) { validate('<h2>Main Content</h2>', 'main-content') }
    assert_raises(Jekyll::Errors::FatalException) { validate('<h3>Footer</h3>', %w[main-content footer]) }
  end

  def test_preserves_noncolliding_html_and_explicit_headings
    html = '<h2 id="intro">Intro</h2><h3>Other section</h3>'
    assert_equal html, validate(html, 'main-content')
  end

  def test_retains_liquid_entity_spelling_in_generated_slugs
    html = '<h2>Cats &amp; Dogs</h2><div id="cats-amp-dogs"></div>'
    assert_raises(Jekyll::Errors::FatalException) { validate(html) }
    html = '<h2>Cats &amp; Dogs</h2><div id="cats-dogs"></div>'
    assert_equal html, validate(html)
  end

  def test_decodes_explicit_id_as_a_browser_does
    assert_raises(Jekyll::Errors::FatalException) { validate('<h2>Intro</h2><span id="&#105;ntro"></span>') }
  end

  def test_skips_headings_that_do_not_receive_generated_permalink_ids
    html = '<h1>Intro</h1><h2 class="no_anchor">Intro</h2><h2>!!!</h2><span id="intro"></span>'
    result = Jekyll.stub(:logger, silent_logger) { validate(html) }
    assert_equal html, result
  end

  def test_ignores_markup_in_comments_raw_text_and_attributes
    html = '<!-- <div id="intro"></div> --><script>"<h2>Intro</h2>"</script>' \
           '<style>/* <h2>Intro</h2> */</style><textarea><h2>Intro</h2></textarea>' \
           "<div data-example='<h2>Intro</h2>'></div><span id=\"intro\"></span>"
    assert_equal html, validate(html)
  end

  def test_malformed_headings_fail
    ['<h2>Unclosed', '<h2>One<h3>Two</h3>', '<h2>Wrong</h3>', '</h2>'].each do |html|
      assert_raises(Jekyll::Errors::FatalException) { validate(html) }
    end
  end

  def test_empty_input_and_missing_page_are_supported
    assert_equal '', validate(nil)
    template = Liquid::Template.parse('{{ html | validate_heading_ids: "intro" }}')
    error = assert_raises(Jekyll::Errors::FatalException) { template.render!('html' => '<h2>Intro</h2>') }
    assert_includes error.message, 'rendered content'
  end
end
