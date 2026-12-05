# frozen_string_literal: true

require 'cgi'
require 'jekyll'
require_relative 'html_scan'

module Jekyll
  module Infrastructure
    # Wraps every top-level `<table>` in rendered HTML in a labeled,
    # keyboard-focusable scroll region:
    #
    #   <div class="table-scroll" tabindex="0" role="region" aria-label="Table">
    #   <table>...</table></div>
    #
    # A table wider than the column widens the whole page on a narrow
    # screen: a table cannot scroll itself without losing its table layout.
    # `.table-scroll` (_sass/_base.scss) scrolls instead, as `.math-display`
    # does for display math. Static HTML cannot tell which tables overflow,
    # so every table is wrapped; one that fits costs one extra Tab stop, as
    # in CodeBlockRegionInjector.
    #
    # The label is the text of the table's `<caption>`, when the caption is
    # its first child, else "Table". kramdown emits no captions, so every
    # Markdown table is labeled "Table"; a raw-HTML table with a caption is
    # named by it.
    #
    # Hook order: priority :low, after FootnotePreviewInjector, like
    # CodeBlockRegionInjector. That injector copies a footnote's body into a
    # hidden, aria-hidden preview; running later keeps the tab stop and
    # region role out of the copy. Today a table in a footnote stops the
    # build there (`<table>` is in neither of its tag sets); if one is ever
    # allowed and renamed to a span, this order still leaves the copy
    # alone. The relative order with CodeBlockRegionInjector does not
    # matter: one rewrites `<pre>` start tags, the other adds markup around
    # `<table>` elements.
    #
    # The full HTML is never parsed and reserialized: a quote-aware scan
    # finds each `<table>` start tag and `</table>` end tag, tracks nesting,
    # and writes the wrapper around the outermost table only. Comments and
    # the raw-text elements `script`, `style`, and `textarea` are passed
    # through unchanged.
    #
    # @pipeline At low `:post_render` priority, wrap each outermost `<table>`
    #   in `div.table-scroll` with `tabindex="0"`, `role="region"`, and the
    #   caption text or `Table` as its `aria-label`. Running after
    #   FootnotePreviewInjector keeps the hidden footnote preview copy free of
    #   a tab stop.
    # @gotcha Only HTML pages are rewritten. Feeds use the document content
    #   before layout and post-render hooks, and Markdown twins are rendered
    #   from source, so neither gets the wrapper.
    # @gotcha A table already inside the exact wrapper this injector writes
    #   is left alone, so a second pass changes nothing. Do not write the
    #   wrapper in templates or posts; this injector owns it.
    # @validator A `</table>` without an open table, or a `<table>` that is
    #   never closed: the scan cannot place the wrapper's end tag.
    module TableRegionInjector
      DEFAULT_LABEL = 'Table'
      WRAPPER_CLASS = 'table-scroll'

      # One token per match: a comment, a raw-text element, a `<table>`
      # start tag with the wrapper this injector writes before it and the
      # caption after it, a `</table>` end tag, or any other start tag
      # (HtmlScan).
      TOKEN = %r{
        #{HtmlScan::SKIPPED}
        | (?<wrapper><div\sclass="#{WRAPPER_CLASS}"\stabindex="0"\srole="region"\saria-label="[^"]*">\s*)?
          (?<table>#{HtmlScan.start_tag('table')})
          (?<caption>\s*#{HtmlScan.start_tag('caption')}(?<caption_body>(?m:.*?))</caption\s*>)?
        | (?<close></table\s*>)
        | #{HtmlScan::OTHER_START_TAG}
      }xi
      TABLE_START = %r{<table[\s/>]}i
      # Tags and comments inside a caption, dropped from its label.
      CAPTION_MARKUP = %r{<!--.*?--> | </?[a-z][^\s/>]*#{HtmlScan::ATTRIBUTES}>}xim
      private_constant :TOKEN, :TABLE_START, :CAPTION_MARKUP

      # @param item [Jekyll::Document, Jekyll::Page]
      # @return [Boolean] True for HTML output that may contain a `<table>`.
      def self.applies_to?(item)
        item.output_ext == '.html' && item.output.to_s.match?(TABLE_START)
      end

      # @param html [String] A rendered page.
      # @param source [String, nil] Names the page in error messages.
      # @return [String] The page with every outermost `<table>` wrapped in
      #   a labeled scroll region.
      def self.inject(html, source: nil)
        # One entry per open table: true when this pass opened a wrapper
        # that the table's end tag must close.
        open_tables = []
        output = html.gsub(TOKEN) do
          match = Regexp.last_match
          if match[:table]
            open_table(match, open_tables)
          elsif match[:close]
            close_table(match[:close], open_tables, source)
          else
            match[0]
          end
        end
        fail_with(source, "#{open_tables.size} <table> never closed") if open_tables.any?

        output
      end

      def self.open_table(match, open_tables)
        wrap = open_tables.empty? && match[:wrapper].nil?
        open_tables.push(wrap)
        return match[0] unless wrap

        label = caption_label(match[:caption_body])
        %(<div class="#{WRAPPER_CLASS}" tabindex="0" role="region" aria-label="#{label}">#{match[0]})
      end
      private_class_method :open_table

      def self.close_table(tag, open_tables, source)
        fail_with(source, "#{tag} without an open <table>") if open_tables.empty?

        open_tables.pop ? "#{tag}</div>" : tag
      end
      private_class_method :close_table

      # @param body [String, nil] The caption's inner HTML.
      # @return [String] The caption's text, whitespace collapsed and
      #   escaped for a double-quoted attribute, or DEFAULT_LABEL.
      def self.caption_label(body)
        text = CGI.unescapeHTML(body.to_s.gsub(CAPTION_MARKUP, ' ')).gsub(/\s+/, ' ').strip
        text.empty? ? DEFAULT_LABEL : CGI.escapeHTML(text)
      end
      private_class_method :caption_label

      def self.fail_with(source, problem)
        where = source ? " in '#{source}'" : ''
        raise Jekyll::Errors::FatalException, "TableRegionInjector: #{problem}#{where}."
      end
      private_class_method :fail_with
    end
  end
end

Jekyll::Hooks.register [:documents, :pages], :post_render, priority: :low do |item|
  next unless Jekyll::Infrastructure::TableRegionInjector.applies_to?(item)

  item.output = Jekyll::Infrastructure::TableRegionInjector.inject(
    item.output, source: item.relative_path,
  )
end
