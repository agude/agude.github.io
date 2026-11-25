# frozen_string_literal: true

require_relative '../../test_helper'

# Tests for Jekyll::SEO::FrontMatterSchema.
class TestFrontMatterSchema < Minitest::Test
  Schema = Jekyll::SEO::FrontMatterSchema
  FakePage = Struct.new(:data, :relative_path)
  FakeSite = Struct.new(:documents, :pages)

  BOOK = {
    'layout' => 'book',
    'title' => 'Dune',
    'date' => Time.new(2024, 1, 2, 3, 4, 5, '-08:00'),
    'book_authors' => 'Frank Herbert',
    'book_number' => 1,
    'rating' => 5,
    'image' => '/files/books/dune.jpg',
    'wikidata_qid' => 'Q190159',
    'isbn' => '978-0-441-17271-9',
    'date_published' => Date.new(1965, 8, 1),
    'same_as_urls' => ['https://en.wikipedia.org/wiki/Dune_(novel)'],
    'series' => nil,
    'categories' => [],
    'tags' => [],
    'slug' => 'dune',
    'ext' => '.md',
    'draft' => false,
    'excerpt' => Object.new,
  }.freeze

  POST = {
    'layout' => 'post',
    'title' => 'A Post',
    'description' => 'About a thing.',
    'date' => Time.new(2024, 1, 2),
    'categories' => ['data-science'],
    'review' => { 'item_name' => 'A Desk' },
    'seo' => { 'date_modified' => '2018-09-24T21:19:35-0700' },
    'is_favorites_list' => 2024,
  }.freeze

  AUTHOR = {
    'layout' => 'author_page',
    'title' => 'Frank Herbert',
    'wikidata_qid' => 'Q7934',
    'same_as_urls' => nil,
    'pen_names' => ['F. H.'],
  }.freeze

  def test_valid_front_matter_passes
    assert_empty book_errors({})
    assert_empty Schema.errors('post', POST, 'post.md')
    assert_empty Schema.errors('author_page', AUTHOR, 'author.md')
    assert_empty Schema.errors('series_page', { 'layout' => 'series_page', 'title' => 'Dune' }, 'series.md')
  end

  def test_accepts_every_documented_book_value_form
    [
      { 'book_authors' => ['Frank Herbert', 'Brian Herbert'] },
      { 'book_number' => 0 },
      { 'book_number' => 1.5 },
      { 'book_number' => 'unassigned' },
      { 'date_published' => 1965 },
      { 'date_published' => '1965-08' },
      { 'date_published' => '1965' },
    ].each { |override| assert_empty book_errors(override), override.inspect }
  end

  def test_rejects_undeclared_keys
    errors = book_errors('qid' => 'Q190159')

    assert_equal 1, errors.size
    assert_match "'dune.md' qid: ", errors.first
    assert_match 'disallowed additional property', errors.first
  end

  def test_rejects_undeclared_nested_keys
    errors = Schema.errors('post', POST.merge('review' => { 'item_nam' => 'A Desk' }), 'post.md')

    assert_match 'review/item_nam', errors.join
  end

  def test_rejects_wrong_types_and_ranges
    {
      'rating' => 6,
      'book_number' => -1,
      'book_authors' => '',
      'date_published' => '65',
      'is_anthology' => 'yes',
      'awards' => 'Hugo',
      'series' => 3,
    }.each do |key, value|
      errors = book_errors(key => value)

      assert_equal 1, errors.size, "#{key}: #{value.inspect} -> #{errors.inspect}"
      assert_match "#{key}: ", errors.first
    end
  end

  def test_malformed_wikidata_qid_names_the_expected_form
    ['Q', 'q190159', 'Q0190159', 'Q190159 ', 'P50', 'https://www.wikidata.org/wiki/Q190159'].each do |qid|
      errors = book_errors('wikidata_qid' => qid)

      assert_equal 1, errors.size, qid
      assert_match "wikidata_qid '#{qid}' is not a Wikidata item ID", errors.first
    end
  end

  def test_scalar_same_as_urls_is_rejected
    errors = Schema.errors('author_page', AUTHOR.merge('same_as_urls' => 'https://example.com'), 'author.md')

    assert_equal ["'author.md' same_as_urls: same_as_urls must be a list, got 'https://example.com'."], errors
  end

  def test_wikidata_url_in_same_as_urls_is_rejected
    url = 'https://www.wikidata.org/wiki/Q190159'
    errors = book_errors('same_as_urls' => ['https://en.wikipedia.org/wiki/Dune_(novel)', url])

    assert_equal 1, errors.size
    assert_match 'same_as_urls/1: same_as_urls lists Wikidata', errors.first
    assert_match url, errors.first
  end

  def test_isbn_type_is_left_to_the_validator
    assert_empty book_errors('isbn' => 306_406_152)
  end

  def test_json_value_converts_yaml_types
    data = {
      'time' => Time.utc(2024, 1, 2),
      'date' => Date.new(2024, 1, 2),
      'list' => [1, nil, true],
      'other' => Object.new,
    }
    expected = { 'time' => '2024-01-02T00:00:00Z', 'date' => '2024-01-02', 'list' => [1, nil, true], 'other' => 'Object' }

    assert_equal expected, Schema.json_value(data)
  end

  def test_items_without_a_schema_are_skipped
    page = FakePage.new({ 'layout' => 'page', 'anything' => 1 }, 'about.md')

    assert_empty Schema.errors_for(page)
  end

  def test_validate_site_reports_every_mismatch_then_stops
    pages = [
      FakePage.new(AUTHOR.merge('wikidata_qid' => 'Q0'), 'a.md'),
      FakePage.new(AUTHOR.merge('extra' => 1), 'b.md'),
    ]
    silent_logger = Object.new
    def silent_logger.error(*); end

    err = Jekyll.stub(:logger, silent_logger) do
      assert_raises(Jekyll::Errors::FatalException) { Schema.validate_site(FakeSite.new([], pages)) }
    end

    assert_match "'a.md' wikidata_qid: ", err.message
    assert_match "'b.md' extra: ", err.message
  end

  def test_validate_site_passes_matching_items
    site = FakeSite.new([], [FakePage.new(AUTHOR, 'a.md')])

    assert_nil Schema.validate_site(site)
  end

  private

  def book_errors(overrides)
    Schema.errors('book', BOOK.merge(overrides), 'dune.md')
  end
end
