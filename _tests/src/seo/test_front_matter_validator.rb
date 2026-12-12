# frozen_string_literal: true

require_relative '../../test_helper'
require_relative '../../../_plugins/src/seo/front_matter_validator'
require_relative '../../../_plugins/src/infrastructure/front_matter_utils' # Ensure this is loaded
require_relative '../../../_plugins/src/infrastructure/typography_utils'

# Tests for Jekyll::SEO::FrontMatterValidator module.
#
# Verifies that the validator correctly checks required front matter fields.
class TestFrontMatterValidator < Minitest::Test
  # Simple struct to mimic Jekyll::Page for testing page_context
  MockPage = Struct.new(:site, :dir, :name, :basename, :url, :relative_path) do
    attr_accessor :data

    def initialize(*args)
      super
      @data = {}
    end

    # Override is_a? to pretend to be a Jekyll::Page
    def is_a?(klass)
      klass == Jekyll::Page || super
    end

    # Satisfy jekyll-sass-converter hook requirements
    def converters
      []
    end
  end

  def setup
    @book_collection_label = 'books'
    @post_collection_label = 'posts'

    # Define base required fields for different types
    @required_for_books = %w[title book_authors book_number] # Rating not required
    @required_for_posts = %w[title date] # 'date' is required for posts

    @site = create_site
    # No need to store/restore original config directly from constant here
    # as we use override/reset methods in the plugin.

    # Silent logger stub to suppress console output during tests
    @silent_logger_stub = silent_logger
  end

  def teardown
    # Reset any test-specific config override after each test
    Jekyll::SEO::FrontMatterValidator.reset_config_for_test
  end

  # Helper to temporarily set the validator's config for a test using the new methods
  def with_validator_config(config)
    Jekyll::SEO::FrontMatterValidator.override_config_for_test(config)
    yield
  ensure
    Jekyll::SEO::FrontMatterValidator.reset_config_for_test # Ensure reset even if test fails
  end

  # --- Tests for 'books' Collection ---
  def test_book_collection_valid_front_matter_passes
    with_validator_config({ @book_collection_label => @required_for_books }) do
      doc = create_doc(
        { 'title' => 'Valid Book', 'book_authors' => ['An Author'], 'book_number' => '1', 'path' => 'valid-book.html' },
        '/valid-book.html',
        'content',
        nil,
        MockCollection.new(nil, @book_collection_label),
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc), 'Should pass with all required fields'
      end
    end
  end

  def test_book_collection_missing_title_raises_error
    with_validator_config({ @book_collection_label => @required_for_books }) do
      doc_data = {
        'title' => nil,
        'book_authors' => ['An Author'],
        'book_number' => '1',
        'path' => 'missing-title.html',
      }
      doc = create_doc(doc_data, '/missing-title.html', 'content', nil, MockCollection.new(nil, @book_collection_label))

      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'missing or has empty required front matter fields: title', err.message
      assert_match "Document in collection '#{@book_collection_label}'", err.message
      assert_match "'missing-title.html'", err.message
    end
  end

  def test_book_collection_empty_book_authors_string_raises_error
    with_validator_config({ @book_collection_label => @required_for_books }) do
      doc_data = {
        'title' => 'Test',
        'book_authors' => '   ',
        'book_number' => '1',
        'path' => 'empty-authors.html',
      }
      doc = create_doc(doc_data, '/empty-authors.html', 'content', nil, MockCollection.new(nil, @book_collection_label))
      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'missing or has empty required front matter fields: book_authors', err.message
    end
  end

  def test_book_collection_empty_book_authors_array_raises_error
    with_validator_config({ @book_collection_label => @required_for_books }) do
      doc_data = {
        'title' => 'Test',
        'book_authors' => ['', nil, '  '],
        'book_number' => '1',
        'path' => 'empty-authors-array.html',
      }
      doc = create_doc(
        doc_data,
        '/empty-authors-array.html',
        'content',
        nil,
        MockCollection.new(nil, @book_collection_label),
      )
      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'missing or has empty required front matter fields: book_authors', err.message
    end
  end

  def test_book_collection_missing_book_number_raises_error
    with_validator_config({ @book_collection_label => @required_for_books }) do
      doc_data = {
        'title' => 'Test',
        'book_authors' => ['Author'],
        'path' => 'missing-book-number.html',
      }
      doc = create_doc(
        doc_data,
        '/missing-book-number.html',
        'content',
        nil,
        MockCollection.new(nil, @book_collection_label),
      )
      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'missing or has empty required front matter fields: book_number', err.message
    end
  end

  def test_book_collection_multiple_missing_fields_raises_error
    with_validator_config({ @book_collection_label => @required_for_books }) do # Requires title, book_authors, book_number
      doc_data = {
        'title' => 'Test', # Only title is present
        'path' => 'multiple-missing-books.html',
      }
      doc = create_doc(
        doc_data,
        '/multiple-missing-books.html',
        'content',
        nil,
        MockCollection.new(nil, @book_collection_label),
      )
      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'book_authors', err.message
      assert_match 'book_number', err.message
      refute_match 'rating', err.message # Ensure rating is NOT listed as missing
    end
  end

  # --- Tests for wikidata_qid (books) ---
  #
  # wikidata_qid is the single source of a book's Wikidata link: the JSON-LD
  # generator builds https://www.wikidata.org/wiki/<QID> from it. Every book
  # needs one, and same_as_urls must not repeat the link, or the two copies
  # drift apart.

  def test_default_config_requires_wikidata_qid_for_books
    doc = create_book_doc('wikidata_qid' => nil)
    err = assert_validation_error(doc)
    assert_match 'missing or has empty required front matter fields: wikidata_qid', err.message
  end

  def test_valid_wikidata_qid_passes_default_config
    doc = create_book_doc
    Jekyll.stub :logger, @silent_logger_stub do
      assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
    end
  end

  def test_malformed_wikidata_qid_raises_error
    ['Q', 'q190159', '190159', 'Q0190159', 'Q190159 ', 'P50', 'https://www.wikidata.org/wiki/Q190159'].each do |qid|
      err = assert_validation_error(create_book_doc('wikidata_qid' => qid))
      assert_match 'wikidata_qid', err.message, "QID #{qid.inspect}"
      assert_match qid.inspect, err.message, "QID #{qid.inspect}"
    end
  end

  def test_wikidata_url_in_same_as_urls_raises_error
    doc = create_book_doc(
      'same_as_urls' => ['https://en.wikipedia.org/wiki/Dune_(novel)', 'https://www.wikidata.org/wiki/Q190159'],
    )
    err = assert_validation_error(doc)
    assert_match 'same_as_urls', err.message
    assert_match 'https://www.wikidata.org/wiki/Q190159', err.message
    assert_match 'wikidata_qid', err.message
  end

  def test_wikidata_checks_skip_unconfigured_collections
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc = create_book_doc('wikidata_qid' => 'bad', 'same_as_urls' => ['https://www.wikidata.org/wiki/Q1'])
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  # same_as_urls must be a list. The link cache and JSON-LD builder read it
  # as one, and a scalar would slip a Wikidata URL past the check above.
  def test_scalar_same_as_urls_raises_error
    [
      create_book_doc('same_as_urls' => 'https://en.wikipedia.org/wiki/Dune_(novel)'),
      create_author_page('same_as_urls' => 'https://www.wikidata.org/wiki/Q2'),
    ].each do |doc|
      err = assert_validation_error(doc)
      assert_match 'same_as_urls must be a list', err.message
    end
  end

  def test_empty_same_as_urls_passes
    # `blog content pages` author stubs write an empty `same_as_urls:` (nil).
    [create_book_doc('same_as_urls' => nil), create_author_page('same_as_urls' => nil)].each do |doc|
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  # YAML 1.1 reads an unquoted `isbn: 0306406152` as an octal Integer with
  # different digits, and the JSON-LD would publish them without any error.
  def test_integer_isbn_raises_error_naming_the_path
    err = assert_validation_error(create_book_doc('isbn' => 51_121_258))
    assert_match 'dune.html', err.message
    assert_match 'isbn', err.message
    assert_match 'Quote the ISBN', err.message
    assert_match 'hyphen', err.message
  end

  def test_valid_isbn_strings_pass
    ['978-0-306-40615-7', '9791090636071', '0306406152', '0 87795 769 x'].each do |isbn|
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(create_book_doc('isbn' => isbn))
      end
    end
  end

  def test_invalid_isbn_strings_raise_error_naming_the_path
    ['978-0-87795-793-7', '978-0-671-87624-0', '0306406153', 'X306406152', '4006381333931', ''].each do |isbn|
      err = assert_validation_error(create_book_doc('isbn' => isbn))
      assert_includes err.message, "Document 'dune.html' has invalid isbn #{isbn.inspect}"
      assert_includes err.message, 'valid check digit'
    end
  end

  def test_nil_and_absent_isbn_pass
    [create_book_doc('isbn' => nil), create_book_doc].each do |doc|
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  # Author pages follow the same rule: their wikidata_qid builds the
  # author's Wikidata link on the author page and in every book review.

  def test_default_config_requires_wikidata_qid_for_author_pages
    err = assert_validation_error(create_author_page('wikidata_qid' => nil))
    assert_match 'missing or has empty required front matter fields: wikidata_qid', err.message
    assert_match "Page with layout 'author_page'", err.message
  end

  def test_valid_author_page_passes_default_config
    Jekyll.stub :logger, @silent_logger_stub do
      assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(create_author_page)
    end
  end

  def test_malformed_author_wikidata_qid_raises_error
    err = assert_validation_error(create_author_page('wikidata_qid' => 'q188987'))
    assert_match 'wikidata_qid', err.message
    assert_match '"q188987"', err.message
  end

  def test_wikidata_url_in_author_same_as_urls_raises_error
    page = create_author_page('same_as_urls' => ['https://www.wikidata.org/wiki/Q188987'])
    err = assert_validation_error(page)
    assert_match 'same_as_urls', err.message
    assert_match 'https://www.wikidata.org/wiki/Q188987', err.message
  end

  # --- Tests for title entity validation ---
  def test_title_without_entities_passes
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc = create_doc(
        { 'title' => 'A Perfectly Normal Title', 'date' => Time.now, 'path' => 'no-entity.html' },
        '/no-entity.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  def test_title_with_nbsp_entity_passes
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc = create_doc(
        { 'title' => 'Clever(ly&nbsp;Terrible)', 'date' => Time.now, 'path' => 'nbsp-title.html' },
        '/nbsp-title.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  def test_title_with_mdash_entity_raises_error
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc = create_doc(
        { 'title' => 'A&mdash;B', 'date' => Time.now, 'path' => 'mdash-title.html' },
        '/mdash-title.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match '&mdash;', err.message
      assert_match 'double-escaped', err.message
      assert_match "'mdash-title.html'", err.message
    end
  end

  def test_title_with_multiple_bad_entities_lists_all
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc = create_doc(
        { 'title' => 'A&mdash;B&ndash;C', 'date' => Time.now, 'path' => 'multi-entity.html' },
        '/multi-entity.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match '&mdash;', err.message
      assert_match '&ndash;', err.message
    end
  end

  def test_title_with_plain_ampersand_passes
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc = create_doc(
        { 'title' => 'A & B', 'date' => Time.now, 'path' => 'ampersand-title.html' },
        '/ampersand-title.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  # --- Tests for 'posts' Collection ---
  def test_post_collection_valid_front_matter_passes_with_date_in_fm
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      # Date explicitly in front matter
      doc = create_doc(
        { 'title' => 'Valid Post FM Date', 'date' => Time.now, 'path' => 'valid-post-fm-date.html' },
        '/valid-post-fm-date.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  def test_post_collection_valid_front_matter_passes_with_date_from_filename
    # Simulate date derived from filename (not in front matter data, but doc.date is set)
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc_data = { 'title' => 'Post Date From Filename', 'path' => '2024-01-01-my-post.md' }
      # create_doc will use the date_str_param to set doc.date and doc.data['date']
      doc = create_doc(
        doc_data,
        '/2024/01/01/my-post.html',
        'content',
        '2024-01-01', # This sets doc.date
        MockCollection.new(nil, @post_collection_label),
      )
      # Even if doc.data['date'] was nil, doc.date (attribute) would be valid.
      # The validator now checks doc.date for posts.
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end

  def test_post_collection_missing_date_raises_error_if_doc_date_is_nil
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc_data = { 'title' => 'Post Truly Missing Date', 'path' => 'post-truly-missing-date.html' }
      doc = create_doc(
        doc_data,
        '/post-truly-missing-date.html',
        'content',
        nil, # No date_str_param
        MockCollection.new(nil, @post_collection_label),
      )
      # create_doc would set doc.date to Time.now if date not in data_overrides and no date_str_param.
      # To simulate Jekyll failing to set a date (e.g. invalid filename and no FM date), we mock doc.date.
      doc.define_singleton_method(:date) { nil }

      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'missing or has empty required front matter fields: date', err.message
      assert_match "'post-truly-missing-date.html'", err.message
    end
  end

  def test_post_collection_date_is_not_time_object_raises_error
    with_validator_config({ @post_collection_label => @required_for_posts }) do
      doc_data = { 'title' => 'Post Bad Date Type', 'path' => 'post-bad-date-type.html' }
      doc = create_doc(
        doc_data,
        '/post-bad-date-type.html',
        'content',
        nil,
        MockCollection.new(nil, @post_collection_label),
      )
      # Override doc.date to return something that is not a Time object
      doc.define_singleton_method(:date) { 'This is not a Time object' }

      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      assert_match 'missing or has empty required front matter fields: date', err.message
      assert_match "'post-bad-date-type.html'", err.message
    end
  end

  # --- Test for documents/pages not configured for validation ---
  def test_unconfigured_document_type_is_skipped
    with_validator_config({ 'other_collection' => ['some_field'] }) do
      doc = create_doc(
        { 'title' => 'Book in Unwatched Collection', 'path' => 'unwatched-book.html' },
        '/unwatched-book.html',
        'content',
        nil,
        MockCollection.new(nil, @book_collection_label),
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end

      page = create_doc(
        { 'layout' => 'unwatched_layout', 'title' => 'Page with Unwatched Layout', 'path' => 'unwatched-page.html' },
        '/unwatched-page.html',
        'content',
        nil,
        nil,
      )
      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(page)
      end
    end
  end

  def test_logs_error_before_raising_exception
    with_validator_config({ @book_collection_label => ['title'] }) do
      doc_data_for_log = { 'path' => 'no-title-for-log-test.html', 'title' => nil } # Explicitly nil title
      doc = create_doc(
        doc_data_for_log,
        '/no-title-for-log-test.html',
        'c',
        nil,
        MockCollection.new(nil, @book_collection_label),
      )
      # doc.data.delete('title') # No longer needed if title is nil in data_overrides

      mock_logger = Minitest::Mock.new
      mock_logger.expect(
        :error,
        nil,
        [
          'FrontMatter Error:',
          lambda { |msg|
            msg.include?("'no-title-for-log-test.html'") && msg.include?('missing or has empty required front matter fields: title')
          },
        ],
      )

      Jekyll.stub :logger, mock_logger do
        assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(doc)
        end
      end
      mock_logger.verify
    end
  end

  # --- Tests for Jekyll::Page validation ---
  def test_page_with_configured_layout_valid_front_matter_passes
    # Create a config that requires validation for a specific layout
    page_layout = 'my_custom_layout'
    required_fields = %w[title custom_field]

    with_validator_config({ page_layout => required_fields }) do
      # Create a Jekyll::Page-like object (not a Document)
      page = MockPage.new(
        @site,
        '',
        'my-page.html',
        'my-page.html',
        '/my-page.html',
        'my-page.html',
      )
      page.data = {
        'layout' => page_layout,
        'title' => 'Valid Page Title',
        'custom_field' => 'Valid Custom Field Value',
      }

      Jekyll.stub :logger, @silent_logger_stub do
        assert_nil Jekyll::SEO::FrontMatterValidator.validate_document(page),
                   'Should pass with all required fields for configured page layout'
      end
    end
  end

  def test_page_with_configured_layout_missing_field_raises_error
    # Create a config that requires validation for a specific layout
    page_layout = 'my_custom_layout'
    required_fields = %w[title custom_field]

    with_validator_config({ page_layout => required_fields }) do
      # Create a Jekyll::Page-like object missing a required field
      page = MockPage.new(
        @site,
        '',
        'missing-field-page.html',
        'missing-field-page.html',
        '/missing-field-page.html',
        'missing-field-page.html',
      )
      page.data = {
        'layout' => page_layout,
        'title' => 'Page Title',
        # custom_field is missing
      }

      err = nil
      Jekyll.stub :logger, @silent_logger_stub do
        err = assert_raises Jekyll::Errors::FatalException do
          Jekyll::SEO::FrontMatterValidator.validate_document(page)
        end
      end

      assert_match 'missing or has empty required front matter fields: custom_field', err.message
      assert_match "Page with layout '#{page_layout}'", err.message
    end
  end

  def create_book_doc(overrides = {})
    data = {
      'title' => 'Dune',
      'book_authors' => ['Frank Herbert'],
      'book_number' => 1,
      'wikidata_qid' => 'Q190159',
      'same_as_urls' => ['https://en.wikipedia.org/wiki/Dune_(novel)'],
      'path' => 'dune.html',
    }.merge(overrides)
    create_doc(data, '/books/dune/', 'content', nil, MockCollection.new(nil, @book_collection_label))
  end

  def create_author_page(overrides = {})
    page = MockPage.new(
      @site,
      '/books/authors/',
      'william_gibson.md',
      'william_gibson',
      '/books/authors/william_gibson/',
      'books/authors/william_gibson.md',
    )
    page.data = {
      'layout' => 'author_page',
      'title' => 'William Gibson',
      'wikidata_qid' => 'Q188987',
      'same_as_urls' => ['https://en.wikipedia.org/wiki/William_Gibson'],
    }.merge(overrides)
    page
  end

  def assert_validation_error(doc)
    Jekyll.stub :logger, @silent_logger_stub do
      assert_raises(Jekyll::Errors::FatalException) do
        Jekyll::SEO::FrontMatterValidator.validate_document(doc)
      end
    end
  end
end

# Tests for Jekyll Hooks registration and execution.
#
# Verifies that the plugin correctly registers and handles Jekyll hooks
# for documents and pages, including exclusion logic.
class TestFrontMatterValidatorHooks < Minitest::Test
  def setup
    @site = create_site
    @silent_logger_stub = silent_logger
  end

  def test_documents_hook_validates_document
    doc = create_doc({ 'title' => 'Test' }, '/test.html')

    # We want to verify validate_document is called.
    mock = Minitest::Mock.new
    mock.expect(:call, nil, [doc])

    Jekyll::SEO::FrontMatterValidator.stub :validate_document, mock do
      Jekyll::Hooks.trigger(:documents, :pre_render, doc)
    end

    mock.verify
  end

  def test_pages_hook_validates_valid_page
    page = TestFrontMatterValidator::MockPage.new(@site, '/', 'valid.html')
    page.data = { 'title' => 'Page' }

    mock = Minitest::Mock.new
    mock.expect(:call, nil, [page])

    Jekyll::SEO::FrontMatterValidator.stub :validate_document, mock do
      Jekyll::Hooks.trigger(:pages, :pre_render, page)
    end

    mock.verify
  end

  def test_pages_hook_skips_nil_name
    page = TestFrontMatterValidator::MockPage.new(@site, '/', nil)

    Jekyll::SEO::FrontMatterValidator.stub :validate_document, ->(_) { flunk 'Should not validate' } do
      Jekyll::Hooks.trigger(:pages, :pre_render, page)
    end
  end

  def test_pages_hook_skips_excluded_names
    ['404.html', 'feed.xml', 'sitemap.xml', 'robots.txt'].each do |name|
      page = TestFrontMatterValidator::MockPage.new(@site, '/', name)

      Jekyll::SEO::FrontMatterValidator.stub :validate_document, ->(_) { flunk "Should not validate #{name}" } do
        Jekyll::Hooks.trigger(:pages, :pre_render, page)
      end
    end
  end

  def test_pages_hook_skips_excluded_extensions
    ['data.json', 'style.css', 'script.js', 'style.scss', 'style.css.map'].each do |name|
      page = TestFrontMatterValidator::MockPage.new(@site, '/', name)

      Jekyll::SEO::FrontMatterValidator.stub :validate_document, ->(_) { flunk "Should not validate #{name}" } do
        Jekyll::Hooks.trigger(:pages, :pre_render, page)
      end
    end
  end

  def test_pages_hook_skips_non_hash_data
    page = TestFrontMatterValidator::MockPage.new(@site, '/', 'valid.html')
    page.data = nil # Not a hash

    Jekyll::SEO::FrontMatterValidator.stub :validate_document, ->(_) { flunk 'Should not validate non-hash data' } do
      Jekyll::Hooks.trigger(:pages, :pre_render, page)
    end
  end

  def test_pages_hook_skips_asset_dirs
    ['/assets/', '/public/'].each do |dir|
      page = TestFrontMatterValidator::MockPage.new(@site, dir, 'asset.html')
      page.data = {}

      Jekyll::SEO::FrontMatterValidator.stub :validate_document, ->(_) { flunk "Should not validate asset in #{dir}" } do
        Jekyll::Hooks.trigger(:pages, :pre_render, page)
      end
    end
  end
end
