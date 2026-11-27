# frozen_string_literal: true

require 'cgi'
require 'jekyll'
require 'liquid'
require 'nokogiri'
require_relative 'html_scan'
require_relative 'html_attributes'
require_relative 'text_processing_utils'

module Jekyll
  module Infrastructure
    # Adds accessible section permalinks to the rendered content passed to the default layout.
    #
    # @pipeline Run after the inner HTML layouts and before the default layout wraps
    #   the content. The filter leaves the sidebar, feed content and Markdown mirrors
    #   outside its scope. FootnotePreviewInjector removes these icons from hover copies.
    # @validator An unclosed heading or a closing tag without a matching opening tag
    #   stops the build with the page path and the offending tag.
    # @gotcha Keep the old Liquid include's slugs for headings without IDs. Liquid
    #   strips tags without decoding entities or removing book hover-preview text,
    #   so that text can appear in a generated ID. Accessible labels decode entities
    #   and omit previews. When IDs collide, only generated IDs receive suffixes.
    module HeadingPermalinksFilter
      TOKEN = %r{
        #{HtmlScan::SKIPPED}
        | (?<opening><h(?<level>[1-6])(?=[\s/>])#{HtmlScan::ATTRIBUTES}>)
        | </h(?<closing_level>[1-6])\s*>
        | #{HtmlScan::OTHER_START_TAG}
      }xi
      ICON = <<~SVG.split.join(' ').gsub('> <', '><').freeze
        <svg class="anchor-link-img" viewBox="0 0 16 16" version="1.1" width="16" height="32" aria-hidden="true">
          <path fill-rule="evenodd" d="M7.775 3.275a.75.75 0 001.06 1.06l1.25-1.25a2 2 0 112.83 2.83l-2.5 2.5a2 2 0
          01-2.83 0 .75.75 0 00-1.06 1.06 3.5 3.5 0 004.95 0l2.5-2.5a3.5 3.5 0 00-4.95-4.95l-1.25 1.25zm-4.69
          9.64a2 2 0 010-2.83l2.5-2.5a2 2 0 012.83 0 .75.75 0 001.06-1.06 3.5 3.5 0 00-4.95 0l-2.5 2.5a3.5 3.5 0
          004.95 4.95l1.25-1.25a.75.75 0 00-1.06-1.06l-1.25 1.25a2 2 0 01-2.83 0z"></path>
        </svg>
      SVG
      private_constant :TOKEN, :ICON

      def heading_permalinks(html)
        html = html.to_s
        output = +''
        offset = 0
        reserved_ids = nil
        each_heading(html) do |opening, closing|
          next if opening[:level] == '1'

          body = html[opening.end(0)...closing.begin(0)]
          heading = decorate_heading(opening[0], body) do |slug|
            reserved_ids ||= Nokogiri::HTML5.fragment(html).css('[id]').to_set { |node| node['id'] }
            reserve_id(slug, reserved_ids)
          end
          output << html[offset...opening.begin(0)] << heading << closing[0]
          offset = closing.end(0)
        end
        output << html[offset..]
      end

      private

      def each_heading(html)
        opening = nil
        html.scan(TOKEN) do
          token = Regexp.last_match
          if token[:opening]
            heading_error("#{opening[0]} is unclosed before #{token[0]}") if opening
            opening = token
          elsif token[:closing_level]
            if !opening || token[:closing_level] != opening[:level]
              expected = opening ? "</h#{opening[:level]}>" : 'an opening heading'
              heading_error("unexpected #{token[0]} (expected #{expected})")
            end
            yield opening, token
            opening = nil
          end
        end
        heading_error("#{opening[0]} is unclosed at the end of the content") if opening
      end

      def heading_error(reason)
        page = @context.registers[:page]
        source = page && (page['path'] || page['url'])
        raise Jekyll::Errors::FatalException, "Heading permalinks in #{source || 'rendered content'}: #{reason}"
      end

      def reserve_id(slug, ids)
        candidate = slug
        suffix = 0
        until ids.add?(candidate)
          suffix += 1
          candidate = "#{slug}-#{suffix}"
        end
        candidate
      end

      def decorate_heading(opening, body)
        # Parse only the start tag so attributes decode as they do in a browser.
        heading = Nokogiri::HTML5.fragment(opening).element_children.first
        return opening + body if heading['class'].to_s.split.include?('no_anchor')

        id = heading['id']
        if id.nil?
          slug = Jekyll::Utils.slugify(@context.invoke('strip_html', body).strip)
          return opening + body if slug.empty?

          id = yield slug
          opening = HtmlAttributes.append(opening, %( id="#{CGI.escapeHTML(id)}"))
        end
        return opening + body if id.empty?

        label = TextProcessingUtils.strip_tags(body).strip
        anchor = %(<a href="##{CGI.escapeHTML(id)}" aria-label="Permalink to #{CGI.escapeHTML(label)}">#{ICON}</a>)
        "#{opening}#{body} #{anchor}"
      end
    end
  end
end

Liquid::Template.register_filter(Jekyll::Infrastructure::HeadingPermalinksFilter)
