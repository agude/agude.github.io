# frozen_string_literal: true

require_relative '../../../test_helper'

# Exercises shared rendering through the public resolver entry points.
class TestLinkResolverSkeleton < Minitest::Test
  def test_reused_instance_does_not_leak_log_output
    site = create_site
    site.data['link_cache']['series'] = { 'the series' => { 'title' => 'The Series', 'url' => '/series/' } }
    site.config['plugin_logging']['RENDER_SERIES_LINK'] = true
    context = create_context({}, { site: site, page: create_doc({}, '/current.html') })
    resolver = Jekyll::Series::SeriesLinkResolver.new(context)

    Jekyll.stub(:logger, silent_logger) do
      assert_includes resolver.resolve('Unknown Series', nil), '[INFO] RENDER_SERIES_LINK_FAILURE'
      refute_includes resolver.resolve('The Series', nil), 'RENDER_SERIES_LINK_FAILURE'
    end
  end

  # Each resolver rejects both unknown statuses and those reserved for another kind of link.
  [
    [Jekyll::Authors::AuthorLinkResolver, ['Example', nil, false], :empty_title],
    [Jekyll::Books::Core::BookLinkResolver, ['Example', nil, nil], :ambiguous],
    [Jekyll::Series::SeriesLinkResolver, ['Example', nil], :ambiguous],
    [Jekyll::ShortStories::ShortStoryResolver, ['Example', nil], :empty_name],
  ].each do |resolver_class, arguments, foreign_status|
    define_method("test_#{resolver_class.name.split('::').last}_rejects_invalid_statuses") do
      resolver = resolver_class.new(nil)
      [:bogus, foreign_status].each do |status|
        resolver.stub(:resolve_data, { status: status }) do
          error = assert_raises(Jekyll::Errors::FatalException) { resolver.resolve(*arguments) }
          assert_includes error.message, "unrecognized status #{status.inspect}"
        end
      end
    end
  end
end
