# frozen_string_literal: true

require 'test_helper'
require 'src/infrastructure/heading_permalinks_filter'

# Covers the Liquid filter's fragment IDs, accessible labels, and HTML scanning.
class TestHeadingPermalinksFilter < Minitest::Test
  def test_preserves_an_existing_id_and_escapes_the_label
    html = %(<h3 id='custom&amp;id' title="1 > 0">Cats &amp; <code>"dogs"</code></h3>)
    output = render(html)
    heading = Nokogiri::HTML5.fragment(output).at_css('h3')

    assert_includes output, %(<h3 id='custom&amp;id' title="1 > 0">Cats &amp; <code>"dogs"</code>)
    assert_equal 'custom&id', heading['id']
    assert_equal '#custom&id', heading.at_css('a')['href']
    assert_equal 'Permalink to Cats & "dogs"', heading.at_css('a')['aria-label']
  end

  def test_generates_the_same_id_as_the_old_include
    heading = Nokogiri::HTML5.fragment(render('<h2>Cats &amp; <em>dogs</em></h2>')).at_css('h2')

    assert_equal 'cats-amp-dogs', heading['id']
    assert_equal '#cats-amp-dogs', heading.at_css('a')['href']
  end

  def test_generated_id_keeps_legacy_preview_text_but_labels_omit_it
    html = '<h2>See <a href="/books/dune/">Dune<!--book-preview-->' \
           '<span> by Frank Herbert</span><!--/book-preview--></a></h2>'
    heading = Nokogiri::HTML5.fragment(render(html)).at_css('h2')

    assert_equal 'see-dune-by-frank-herbert', heading['id']
    assert_equal 'Permalink to See Dune', heading.at_css('a[aria-label]')['aria-label']
  end

  def test_permalink_uses_the_id_as_decoded_by_an_html5_parser
    cases = {
      'section&copy;' => 'section©',
      'section&copy' => 'section©',
      'section&copy=example' => 'section&copy=example',
      'section&amp;copy;' => 'section&copy;',
    }

    cases.each do |source_id, decoded_id|
      opening = %(<h2 id="#{source_id}">)
      output = render("#{opening}Heading</h2>")
      heading = Nokogiri::HTML5.fragment(output).at_css('h2')

      assert output.start_with?(opening)
      assert_equal decoded_id, heading['id']
      assert_equal "##{decoded_id}", heading.at_css('a')['href']
    end
  end

  def test_leaves_out_of_scope_headings_and_other_markup_byte_identical
    html = <<~HTML
      <h1 id="page">Title</h1>
      <h2 class="other no_anchor">Skipped</h2>
      <h2 id="">Blank ID</h2>
      <h6>!!!</h6>
      <!-- <h2>Comment</h2> -->
      <script type="application/json">"<h2>Script</h2>"</script>
      <textarea><h2>Example</h2></textarea>
      <p data-example="<h3>Attribute</h3>">Text  here.</p>
    HTML

    assert_equal html, render(html)
  end

  def test_preserves_heading_markup_containing_a_closing_tag_in_a_comment
    output = render('<H6 id="target"><!-- </h6> -->End</H6>TAIL')

    assert_includes output, '<!-- </h6> -->End <a href="#target"'
    assert output.end_with?('</a></H6>TAIL')
  end

  def test_reports_malformed_headings_with_the_source_path
    cases = {
      '<h2>Heading<h3>Next</h3>' => '<h2> is unclosed before <h3>',
      '<h2>Heading' => '<h2> is unclosed at the end of the content',
      '<h2>Heading</h3>' => 'unexpected </h3> (expected </h2>)',
      '</h3>' => 'unexpected </h3> (expected an opening heading)',
    }

    cases.each do |html, message|
      error = assert_raises(Jekyll::Errors::FatalException) { render(html) }
      assert_equal "Heading permalinks in headings.md: #{message}", error.message
    end
  end

  def test_reserves_explicit_ids_and_suffixes_only_generated_collisions
    output = render(<<~HTML)
      <span id="intro-1"></span>
      <h2>Intro</h2>
      <h3>Intro</h3>
      <h2 id="intro">Explicit ID</h2>
      <h2>Other</h2>
      <h3>Other</h3>
    HTML
    headings = Nokogiri::HTML5.fragment(output).css('h2, h3')
    ids = %w[intro-2 intro-3 intro other other-1]

    assert_equal(ids, headings.map { |heading| heading['id'] })
    assert_equal(ids.map { |id| "##{id}" }, headings.css('a').map { |link| link['href'] })
    assert_includes output, '<h2 id="intro">Explicit ID'
  end

  private

  def render(html)
    Liquid::Template.parse('{{ html | heading_permalinks }}').render!(
      { 'html' => html }, registers: { page: { 'path' => 'headings.md' } },
    )
  end
end
