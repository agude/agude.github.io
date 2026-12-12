# frozen_string_literal: true

module Jekyll
  module Posts
    # Utility module for combining and sorting posts and books for feed generation.
    module FeedUtils
      DEFAULT_LIMIT = 5

      # Combines posts and books, sorts them by date, and returns a limited number.
      #
      # @param site [Jekyll::Site] The Jekyll site object.
      # @param limit [Integer, nil] The maximum number of items to return.
      #   When nil, reads from site.config['display_limits']['front_page_feed'],
      #   falling back to DEFAULT_LIMIT.
      # @return [Array<Jekyll::Document>] An array of Jekyll documents (posts or books).
      def self.get_combined_feed_items(site:, limit: nil)
        limit ||= site.config.dig('display_limits', 'front_page_feed') || DEFAULT_LIMIT
        items = [site.posts, site.collections['books']].flat_map do |collection|
          docs = collection&.docs
          next [] unless docs.is_a?(Array)

          docs.select { |item| item.data['published'] != false && item.date.is_a?(Time) }
        end
        items.sort_by(&:date).reverse.slice(0, limit)
      end
    end
  end
end
