# frozen_string_literal: true

require 'date'
require 'time'
require 'jekyll'
require 'json_schemer'
require 'yaml'

module Jekyll
  # Namespace for SEO-related plugins and utilities.
  module SEO
    # Checks the front matter of books, posts, author pages, and series pages
    # against `_plugins/schemas/front_matter.yml` once Jekyll has read the
    # site, before any generator runs.
    #
    # @validator Front matter on a book, post, author page, or series page
    #   that does not match its schema: an undeclared key, a value of the
    #   wrong type or range, a malformed `wikidata_qid`, a `same_as_urls`
    #   that is not a list, or a Wikidata URL in `same_as_urls`. Every
    #   mismatch in the site is reported before the build stops.
    module FrontMatterSchema
      SCHEMA_PATH = File.expand_path('../../schemas/front_matter.yml', __dir__)

      # Schema `$defs` entry for each collection label or page layout.
      SCHEMA_FOR_COLLECTION = { 'books' => 'book', 'posts' => 'post' }.freeze
      SCHEMA_FOR_LAYOUT = { 'author_page' => 'author_page', 'series_page' => 'series_page' }.freeze

      def self.validate_site(site)
        errors = (site.documents + site.pages).flat_map { |item| errors_for(item) }
        return if errors.empty?

        errors.each { |error| Jekyll.logger.error 'FrontMatter Error:', error }
        raise Jekyll::Errors::FatalException,
              "Front matter does not match _plugins/schemas/front_matter.yml:\n#{errors.join("\n")}"
      end

      # @return [Array<String>] one message per schema mismatch; empty when the
      #   item has no schema or matches it.
      def self.errors_for(item)
        name = schema_name(item)
        name ? errors(name, item.data, item.relative_path) : []
      end

      # @param name [String] a `$defs` entry in the schema file.
      # @param data [Hash] front matter as Jekyll loaded it.
      # @param path [String] the source path named in each message.
      # @return [Array<String>] one message per schema mismatch.
      def self.errors(name, data, path)
        schemer(name).validate(json_value(data)).map do |error|
          "'#{path}' #{location(error)}#{error.fetch('error')}"
        end
      end

      def self.schema_name(item)
        if item.is_a?(Jekyll::Document)
          SCHEMA_FOR_COLLECTION[item.collection.label]
        else
          SCHEMA_FOR_LAYOUT[item.data['layout']]
        end
      end

      def self.schemer(name)
        @schemers ||= {}
        @schemers[name] ||= root_schema.ref("#/$defs/#{name}")
      end

      def self.root_schema
        @root_schema ||= JSONSchemer.schema(YAML.safe_load_file(SCHEMA_PATH, aliases: true))
      end

      # Converts YAML-loaded front matter to the JSON types the schema
      # describes. Times and dates become ISO 8601 strings. Any other object
      # (the Jekyll::Excerpt Jekyll stores as `excerpt`) becomes its class
      # name; calling `to_s` on an excerpt would render it.
      def self.json_value(value)
        case value
        when Hash then value.to_h { |key, item| [key.to_s, json_value(item)] }
        when Array then value.map { |item| json_value(item) }
        when Time, Date then value.iso8601
        when String, Integer, Float, true, false, nil then value
        else value.class.name
        end
      end

      def self.location(error)
        pointer = error.fetch('data_pointer')
        pointer.empty? ? '' : "#{pointer.delete_prefix('/')}: "
      end
    end

    Jekyll::Hooks.register :site, :post_read do |site|
      Jekyll::SEO::FrontMatterSchema.validate_site(site)
    end
  end
end
