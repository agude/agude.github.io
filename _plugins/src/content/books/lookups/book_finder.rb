# frozen_string_literal: true

require 'date'
require_relative '../../../infrastructure/text_processing_utils'
require_relative '../core/book_data_utils'

module Jekyll
  module Books
    module Lookups
      # Finds a book document by normalized title and optional date.
      #
      # Searches the books collection for a book with a matching title,
      # using case-insensitive and whitespace-normalized comparison.
      # If a date is provided, filters to only books with that exact date.
      # Without a date, prefers a current review over an archive.
      # Returns a hash with :book (the found document or nil) and :error
      # (nil on success, or a hash with :type on failure).
      class BookFinder
        def initialize(site:, title:, date: nil)
          @site = site
          @title = title
          @date = date
        end

        def find
          return error_result(:invalid_input) unless @site && @title

          normalized_title = Jekyll::Infrastructure::TextProcessingUtils.normalize_title(@title)
          return error_result(:invalid_input) if normalized_title.empty?

          candidates = find_candidates_by_title(normalized_title)

          if @date
            find_by_date(candidates)
          else
            find_without_date(candidates)
          end
        end

        private

        def find_candidates_by_title(normalized_title)
          @site.collections['books'].docs.select do |book|
            next if book.data['published'] == false

            Jekyll::Infrastructure::TextProcessingUtils.normalize_title(book.data['title']) == normalized_title
          end
        end

        def find_by_date(candidates)
          target_date = parse_date(@date)
          return error_result(:invalid_date) unless target_date

          book = candidates.find { |candidate| Core::BookDataUtils.review_date_matches?(candidate.data['date'], target_date) }
          return error_result(:date_not_found) unless book

          { book: book, error: nil }
        end

        def find_without_date(candidates)
          book = candidates.find { |candidate| !candidate.data['canonical_url'] } || candidates.first
          return error_result(:not_found) unless book

          { book: book, error: nil }
        end

        def parse_date(date_input)
          return date_input if date_input.is_a?(Date)

          Date.parse(date_input.to_s)
        rescue ArgumentError
          nil
        end

        def error_result(type)
          { book: nil, error: { type: type } }
        end
      end
    end
  end
end
