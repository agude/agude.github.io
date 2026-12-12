# frozen_string_literal: true

require_relative '../../../test_helper'

# Verifies which posts and books appear in the combined feed and in what order.
class TestFeedUtils < Minitest::Test
  Feed = Jekyll::Posts::FeedUtils

  def setup
    @posts = [
      create_doc({ 'date' => Time.utc(2024, 6, 3) }, '/older-post/'),
      create_doc({ 'date' => Time.utc(2024, 6, 5) }, '/newer-post/'),
      create_doc({ 'date' => Time.utc(2024, 6, 1) }, '/oldest-post/'),
    ]
    @books = [
      create_doc({ 'date' => Time.utc(2024, 6, 4) }, '/newer-book/'),
      create_doc({ 'date' => Time.utc(2024, 6, 2) }, '/older-book/'),
      create_doc({ 'date' => Time.utc(2024, 6, 6) }, '/newest-book/'),
    ]
    @site = create_site({}, { 'books' => @books }, [], @posts)
    @ordered_items = [@books[2], @posts[1], @books[0], @posts[0], @books[1], @posts[2]]
  end

  def test_default_limit_returns_most_recent_items_across_both_collections
    assert_equal @ordered_items.first(5), Feed.get_combined_feed_items(site: @site)
  end

  def test_reads_limit_from_config
    @site.config['display_limits'] = { 'front_page_feed' => 2 }

    assert_equal @ordered_items.first(2), Feed.get_combined_feed_items(site: @site)
  end

  def test_explicit_limit_overrides_config
    @site.config['display_limits'] = { 'front_page_feed' => 2 }

    assert_equal @ordered_items.first(4), Feed.get_combined_feed_items(site: @site, limit: 4)
  end

  def test_excludes_unpublished_posts_and_books
    @posts[1].data['published'] = false
    @books[2].data['published'] = false

    assert_equal [@books[0], @posts[0], @books[1], @posts[2]],
                 Feed.get_combined_feed_items(site: @site, limit: 10)
  end

  def test_ignores_items_without_a_time_date
    @posts[1].define_singleton_method(:date) { '2024-06-05' }
    @books[2].define_singleton_method(:date) { nil }

    assert_equal [@books[0], @posts[0], @books[1], @posts[2]],
                 Feed.get_combined_feed_items(site: @site, limit: 10)
  end

  def test_keeps_books_when_posts_collection_is_missing
    @site.posts = nil

    assert_equal [@books[2], @books[0], @books[1]], Feed.get_combined_feed_items(site: @site)
  end

  def test_keeps_posts_when_books_collection_is_missing
    @site.collections.delete('books')

    assert_equal [@posts[1], @posts[0], @posts[2]], Feed.get_combined_feed_items(site: @site)
  end

  def test_keeps_books_when_post_documents_are_not_an_array
    @site.posts.docs = 'invalid posts'

    assert_equal [@books[2], @books[0], @books[1]], Feed.get_combined_feed_items(site: @site)
  end

  def test_keeps_posts_when_book_documents_are_not_an_array
    @site.collections['books'].docs = 'invalid books'

    assert_equal [@posts[1], @posts[0], @posts[2]], Feed.get_combined_feed_items(site: @site)
  end

  def test_returns_empty_array_when_no_items_qualify
    @site.posts.docs = [@posts.first]
    @posts.first.data['published'] = false
    @site.collections['books'].docs = [@books.first]
    @books.first.define_singleton_method(:date) { nil }

    assert_empty Feed.get_combined_feed_items(site: @site)
  end
end
