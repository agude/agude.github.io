# frozen_string_literal: true

require_relative '../../../test_helper'

# Tests JSON-LD metadata consistency across reviews sharing a Book identity.
class TestBookMetadataConsistencyValidator < Minitest::Test
  def test_matching_family_metadata_passes
    canonical = book({ 'isbn' => '978-0-306-40615-7', 'language' => 'EN', 'date_published' => '1989' }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'isbn' => '0-306-40615-2', 'language' => 'en', 'date_published' => '1989-06' }, '/books/a/old/')

    validator([canonical, archived]).validate
  end

  def test_conflicting_isbn_raises
    canonical = book({ 'isbn' => '978-0-306-40615-7' }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'isbn' => '978-1-4028-9462-6' }, '/books/a/old/')

    error = assert_raises(Jekyll::Errors::FatalException) { validator([canonical, archived]).validate }
    assert_includes error.message, 'isbn'
    assert_includes error.message, '/books/a/old/'
  end

  def test_conflicting_language_raises_and_missing_language_defaults_to_english
    english = book({}, '/books/a/')
    french = book({ 'canonical_url' => '/books/a/', 'language' => 'fr' }, '/books/a/old/')

    error = assert_raises(Jekyll::Errors::FatalException) { validator([english, french]).validate }
    assert_includes error.message, 'language'
  end

  def test_missing_non_language_metadata_is_allowed
    canonical = book({}, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'isbn' => '9780306406157', 'date_published' => '1989-06-12' }, '/books/a/old/')

    validator([canonical, archived]).validate
  end

  def test_conflicting_dates_at_shared_precision_raise
    canonical = book({ 'date_published' => '1989-06' }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'date_published' => '1989-07' }, '/books/a/old/')

    error = assert_raises(Jekyll::Errors::FatalException) { validator([canonical, archived]).validate }
    assert_includes error.message, 'date_published'
  end

  def test_unrelated_books_with_different_metadata_remain_separate
    first = book({ 'isbn' => '9780306406157' }, '/books/a/')
    second = book({ 'isbn' => '9781402894626' }, '/books/b/')

    validator([first, second]).validate
  end

  def test_same_as_subsets_are_not_treated_as_conflicts
    canonical = book({ 'same_as_urls' => ['https://www.wikidata.org/entity/Q1'] }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'same_as_urls' => ['https://www.wikidata.org/entity/Q1', 'https://example.com/book'] }, '/books/a/old/')

    validator([canonical, archived]).validate
  end

  def test_different_wikidata_entities_for_shared_book_id_raise
    canonical = book({ 'same_as_urls' => ['https://www.wikidata.org/wiki/Q123'] }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'same_as_urls' => ['https://www.wikidata.org/entity/Q456'] }, '/books/a/old/')

    error = assert_raises(Jekyll::Errors::FatalException) { validator([canonical, archived]).validate }
    assert_includes error.message, 'same_as_urls'
    assert_includes error.message, 'Q123'
    assert_includes error.message, 'Q456'
  end

  def test_different_work_qids_for_shared_book_id_raise
    canonical = book({ 'wikidata_qid' => 'Q123' }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'wikidata_qid' => 'Q456' }, '/books/a/old/')

    error = assert_raises(Jekyll::Errors::FatalException) { validator([canonical, archived]).validate }
    assert_includes error.message, 'wikidata_qid'
  end

  def test_different_non_wikidata_links_do_not_raise
    canonical = book({ 'same_as_urls' => ['https://catalog.example/a'] }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'same_as_urls' => ['https://catalog.example/b'] }, '/books/a/old/')

    validator([canonical, archived]).validate
  end

  def test_integration_conflicting_family_metadata_breaks_site_creation
    canonical = book({ 'isbn' => '9780306406157' }, '/books/a/')
    archived = book({ 'canonical_url' => '/books/a/', 'isbn' => '9781402894626' }, '/books/a/old/')

    error = assert_raises(Jekyll::Errors::FatalException) do
      create_site({}, { 'books' => [canonical, archived] })
    end

    assert_includes error.message, 'BookMetadataConsistencyValidator'
  end

  private

  def book(metadata, url)
    create_doc({ 'title' => 'Book', 'published' => true }.merge(metadata), url)
  end

  def validator(books)
    site = MockSite.new(
      build_test_site_config({}),
      { 'books' => MockCollection.new(books, 'books') },
      [],
      MockCollection.new([], 'posts'),
      '',
      '',
      [create_mock_converter({})],
      {},
      {},
    )
    Jekyll::Infrastructure::LinkCache::BookMetadataConsistencyValidator.new(site)
  end
end
