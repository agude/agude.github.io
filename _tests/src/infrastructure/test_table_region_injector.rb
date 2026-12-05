# frozen_string_literal: true

require 'test_helper'
require 'src/infrastructure/footnote_preview_injector'
require 'src/infrastructure/table_region_injector'

# Tests for TableRegionInjector: every outermost <table> in rendered HTML is
# wrapped in a labeled, keyboard-focusable scroll region.
class TestTableRegionInjector < Minitest::Test
  Injector = Jekyll::Infrastructure::TableRegionInjector

  TABLE = '<table><thead><tr><th>a</th></tr></thead><tbody><tr><td>1</td></tr></tbody></table>'

  def inject(html)
    Injector.inject(html, source: '_posts/post.md')
  end

  def region(label = 'Table')
    %(<div class="table-scroll" tabindex="0" role="region" aria-label="#{label}">)
  end

  def test_table_is_wrapped
    assert_equal "<p>x</p>#{region}#{TABLE}</div><p>y</p>", inject("<p>x</p>#{TABLE}<p>y</p>")
  end

  def test_kramdown_table_keeps_its_attributes_and_whitespace
    html = %(<table class="data">\n  <thead>\n    <tr>\n      <th>a</th>\n    </tr>\n  </thead>\n</table>\n)
    assert_equal "#{region}#{html.chomp}</div>\n", inject(html)
  end

  def test_every_table_in_page_is_wrapped
    output = inject("#{TABLE}<p>x</p><TABLE><tr><td>2</td></tr></TABLE >")
    assert_equal 2, output.scan(region).size
    assert_equal 2, output.scan(%r{</table\s*></div>}i).size
  end

  def test_caption_names_the_region
    html = '<table><caption>Dataset sizes</caption><tr><td>1</td></tr></table>'
    assert_equal "#{region('Dataset sizes')}#{html}</div>", inject(html)
  end

  def test_caption_markup_and_whitespace_are_dropped_from_the_label
    html = %(<table>\n  <caption class="c">\n Sizes of <em>all</em><!-- note -->\n datasets </caption></table>)
    assert_includes inject(html), region('Sizes of all datasets')
  end

  def test_caption_text_is_escaped_for_the_attribute
    html = %(<table><caption>Rock &amp; "Roll" &lt;3</caption></table>)
    assert_includes inject(html), region('Rock &amp; &quot;Roll&quot; &lt;3')
  end

  def test_empty_caption_gets_the_default_label
    assert_includes inject('<table><caption> <b></b> </caption></table>'), region
  end

  def test_caption_that_is_not_the_first_child_is_ignored
    assert_includes inject('<table><tr><td>1</td></tr><caption>Late</caption></table>'), region
  end

  def test_nested_table_is_not_wrapped_again
    html = "<table><tr><td>#{TABLE}</td></tr></table>"
    assert_equal "#{region}#{html}</div>", inject(html)
  end

  def test_tables_inside_comment_raw_text_and_attribute_are_unchanged
    html = '<!-- <table></table> --><script>let s = "<table>";</script>' \
           '<style>/* </table> */</style><textarea><table></textarea><a title="<table>">x</a>'
    assert_equal html, inject(html)
  end

  def test_prefix_named_tags_are_unchanged
    html = '<tablet>x</tablet><math><mtable><mtr><mtd><mi>x</mi></mtd></mtr></mtable></math>'
    assert_equal html, inject(html)
  end

  # FootnotePreviewInjector renames block tags in its hidden copy to spans.
  def test_preview_span_copy_is_unchanged
    html = '<span class="fnp fnp-table"><span class="fnp fnp-tr">x</span></span>'
    assert_equal html, inject(html)
  end

  def test_second_pass_changes_nothing
    html = "<p>x</p>#{TABLE}<table><caption>C</caption><tr><td>#{TABLE}</td></tr></table>"
    once = inject(html)
    assert_equal once, inject(once)
  end

  def test_unclosed_table_stops_the_build
    error = assert_raises(Jekyll::Errors::FatalException) { inject('<table><tr><td>1</td></tr>') }
    assert_includes error.message, 'never closed'
    assert_includes error.message, '_posts/post.md'
  end

  def test_stray_end_tag_stops_the_build
    error = assert_raises(Jekyll::Errors::FatalException) { inject('<p>x</p></table>') }
    assert_includes error.message, 'without an open <table>'
    assert_includes error.message, '_posts/post.md'
  end

  def test_applies_only_to_html_with_table
    item = Struct.new(:output_ext, :output)
    assert Injector.applies_to?(item.new('.html', '<TABLE class="x">'))
    refute Injector.applies_to?(item.new('.html', '<p>table</p><tablet>'))
    refute Injector.applies_to?(item.new('.xml', '<table>'))
    refute Injector.applies_to?(item.new('.html', nil))
  end

  # The hidden footnote preview copy must not get a tab stop, so the wrapper
  # is added only after FootnotePreviewInjector has run.
  def test_hook_runs_after_footnote_preview_injector
    priorities = Jekyll::Hooks.instance_variable_get(:@hook_priority)
    registry = Jekyll::Hooks.instance_variable_get(:@registry)[:documents][:post_render]
    hook_for = ->(file) { registry.find { |hook| hook.source_location.first.end_with?(file) } }
    table = priorities.fetch(hook_for.call('table_region_injector.rb'))
    footnote = priorities.fetch(hook_for.call('footnote_preview_injector.rb'))
    assert_operator (table <=> footnote), :>, 0
  end
end
