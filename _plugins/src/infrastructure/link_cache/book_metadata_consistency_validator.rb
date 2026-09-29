# frozen_string_literal: true

module Jekyll
  module Infrastructure
    module LinkCache
      # Rejects contradictory JSON-LD metadata on reviews that share a Book ID.
      # Missing values are allowed because older reviews may not have complete
      # metadata; only two explicit, incompatible values are a conflict.
      #
      # @validator Published reviews sharing a local canonical book URL have
      #   conflicting ISBN, language, publication-date, or Wikidata identity
      #   metadata.
      class BookMetadataConsistencyValidator
        FIELDS = %w[isbn language date_published wikidata_qid].freeze
        WIKIDATA_ENTITY_URL = %r{\Ahttps?://(?:www\.)?wikidata\.org/(?:wiki|entity)/(Q[1-9]\d*)/?\z}i

        def initialize(site)
          @site = site
        end

        def validate
          errors = family_errors
          return if errors.empty?

          message = +'BookMetadataConsistencyValidator: Reviews sharing a Book ID ' \
                     "have conflicting metadata:\n"
          errors.each { |error| message << "  - #{error}\n" }
          raise Jekyll::Errors::FatalException, message
        end

        private

        def family_errors
          return [] unless @site.collections.key?('books')

          published_books = @site.collections['books'].docs.reject { |book| book.data['published'] == false }
          families = published_books.group_by { |book| canonical_url(book) }
          families.values.select { |books| books.length > 1 }.flat_map { |books| errors_for_family(books) }
        end

        def canonical_url(book)
          url = book.data['canonical_url']
          url.to_s.start_with?('/') ? url.chomp('/') : book.url.to_s.chomp('/')
        end

        def errors_for_family(books)
          field_errors = FIELDS.flat_map do |field|
            values = books.filter_map do |book|
              value = normalized_value(field, book.data[field])
              [book, value] unless value.nil?
            end
            next [] unless conflicting?(values)

            urls = values.map { |book, value| "#{book.url}=#{Array(value).join(',')}" }.join('; ')
            ["#{field} for #{books.map(&:url).join(', ')}: #{urls}"]
          end
          field_errors + wikidata_identity_errors(books)
        end

        def wikidata_identity_errors(books)
          identities = books.flat_map do |book|
            Array(book.data['same_as_urls']).filter_map do |url|
              qid = WIKIDATA_ENTITY_URL.match(url.to_s.strip)&.captures&.first
              [book.url, qid.upcase] if qid
            end
          end
          return [] if identities.map(&:last).uniq.length < 2

          details = identities.map { |url, qid| "#{url}=#{qid}" }.join('; ')
          ["same_as_urls identifies different Wikidata entities: #{details}"]
        end

        def normalized_value(field, value)
          case field
          when 'isbn'
            normalize_isbn(value)
          when 'language'
            normalize_language(value)
          when 'date_published'
            normalize_date(value)
          when 'wikidata_qid'
            normalize_text(value)&.upcase
          end
        end

        def normalize_isbn(value)
          text = normalize_text(value)
          normalized = text&.gsub(/[^0-9x]/i, '')&.upcase
          return unless normalized

          return isbn13_from_isbn10(normalized) if normalized.match?(/\A[0-9]{9}[0-9X]\z/)
          return normalized if normalized.match?(/\A978[0-9]{10}\z/)

          normalized
        end

        def normalize_language(value)
          text = normalize_text(value)
          (text || 'en').downcase
        end

        def normalize_text(value)
          return if value.nil?

          text = value.to_s.strip
          text unless text.empty?
        end

        def isbn13_from_isbn10(isbn)
          digits = "978#{isbn[0, 9]}"
          checksum = digits.chars.each_with_index.sum do |digit, index|
            digit.to_i * (index.even? ? 1 : 3)
          end
          "#{digits}#{(10 - (checksum % 10)) % 10}"
        end

        def normalize_date(value)
          text = normalize_text(value)
          return unless text

          match = text.match(/\A(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?\z/)
          match ? match.captures.compact : [text]
        end

        def conflicting?(values)
          values.combination(2).any? do |left, right|
            left_components = left.last
            right_components = right.last
            if left_components.is_a?(Array) && right_components.is_a?(Array)
              left_components.zip(right_components).any? { |a, b| a && b && a != b }
            else
              left_components != right_components
            end
          end
        end
      end
    end
  end
end
