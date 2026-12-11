# frozen_string_literal: true

require 'date'

module Jekyll
  module Books
    module Core
      # Utility module for parsing and processing book-related data.
      module BookDataUtils
        # Parses a book number value into a Float for sorting purposes.
        #
        # @param book_number_raw [String, Integer, Float, nil] The raw book number value
        # @return [Float] The parsed book number, or Float::INFINITY if invalid
        def self.parse_book_number(book_number_raw)
          return Float::INFINITY if book_number_raw.nil? || book_number_raw.to_s.strip.empty?

          Float(book_number_raw.to_s)
        rescue ArgumentError
          Float::INFINITY
        end

        # Compares a stored review date to an already parsed filter date.
        # A missing or malformed review date never matches.
        def self.review_date_matches?(stored_date, target_date)
          return false unless stored_date

          date = case stored_date
                 when Date then stored_date
                 when Time then stored_date.to_date
                 else Date.parse(stored_date.to_s)
                 end
          date == target_date
        rescue ArgumentError
          false
        end
      end
    end
  end
end
