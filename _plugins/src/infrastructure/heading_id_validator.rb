# frozen_string_literal: true

require 'jekyll'
require 'liquid'
require 'nokogiri'
require_relative 'html_scan'

module Jekyll
  module Infrastructure
    # Protects existing fragment destinations before the Liquid permalink include
    # generates IDs for raw HTML headings without an ID.
    #
    # @pipeline The default layout passes its rendered main ID alongside the
    #   inner content. Reserve every explicit content ID before examining h2-h6,
    #   so a later destination is protected just as an earlier one is.
    # @validator A generated heading slug matching an explicit content or layout
    #   ID raises FatalException with the page path. Malformed headings also fail.
    # @gotcha Compute slugs from the original heading body using Liquid strip_html
    #   and Jekyll slugify, exactly as anchor_headings.html does. Parsing and
    #   serializing the body first can change entity spellings and fragments.
    #   This filter validates without rewriting HTML or suffixing existing IDs.
    module HeadingIdValidator
      TOKEN = %r{
        #{HtmlScan::SKIPPED}
        | (?<opening><h(?<level>[1-6])(?=[\s/>])#{HtmlScan::ATTRIBUTES}>)
        | </h(?<closing_level>[1-6])\s*>
        | #{HtmlScan::OTHER_START_TAG}
      }xi
      private_constant :TOKEN

      # @param html [String] Inner layouts' rendered HTML, before permalinks.
      # @param layout_ids [String, Array<String>] IDs rendered by the outer layout.
      # @return [String] The original HTML, unchanged.
      def validate_heading_ids(html, layout_ids = [])
        html = html.to_s
        reserved = Nokogiri::HTML5.fragment(html).css('[id]').to_set { |node| node['id'] }
        reserved.merge(Array(layout_ids))
        each_heading_for_id_validation(html) do |opening, closing|
          next if opening[:level] == '1'

          heading = Nokogiri::HTML5.fragment(opening[0]).element_children.first
          next if heading.key?('id') || heading['class'].to_s.include?('no_anchor')

          body = html[opening.end(0)...closing.begin(0)]
          slug = Jekyll::Utils.slugify(@context.invoke('strip_html', body).strip)
          next if slug.empty? || !reserved.include?(slug)

          heading_id_error(
            "generated heading ID '#{slug}' collides with an explicit content or layout ID; " \
            'give the heading a unique explicit ID',
          )
        end
        html
      end

      private

      def each_heading_for_id_validation(html)
        opening = nil
        html.scan(TOKEN) do
          token = Regexp.last_match
          if token[:opening]
            heading_id_error("#{opening[0]} is unclosed before #{token[0]}") if opening
            opening = token
          elsif token[:closing_level]
            heading_id_error("unexpected #{token[0]}") if !opening || token[:closing_level] != opening[:level]
            yield opening, token
            opening = nil
          end
        end
        heading_id_error("#{opening[0]} is unclosed at the end of the content") if opening
      end

      def heading_id_error(reason)
        page = @context.registers[:page]
        source = page && (page['path'] || page['url'])
        raise Jekyll::Errors::FatalException, "HeadingIdValidator in #{source || 'rendered content'}: #{reason}"
      end
    end
  end
end

Liquid::Template.register_filter(Jekyll::Infrastructure::HeadingIdValidator)
