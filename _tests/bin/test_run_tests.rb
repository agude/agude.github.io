# frozen_string_literal: true

require_relative '../test_helper'
require_relative 'bin_script_helper'

# Covers _bin/run_tests.rb, the entry point CI and Make use for Ruby tests.
# Each test runs the script in a fixture directory whose test_helper.rb only
# starts Minitest and reports whether the coverage thresholds would apply.
class TestRunTests < Minitest::Test
  include BinScriptHelper

  SCRIPT = 'run_tests.rb'
  HELPER = <<~RUBY
    require 'minitest/autorun'
    puts "partial=\#{ENV['COVERAGE_PARTIAL'].inspect}"
  RUBY

  def test_runs_every_test_file_and_applies_coverage_thresholds
    in_test_dir do |dir|
      write_test(dir, '_tests/test_first.rb')
      write_test(dir, '_tests/src/deep/test_second.rb')

      output, status = run_bin_script(SCRIPT, dir)

      assert_predicate status, :success?, output
      assert_includes output, 'ran _tests/test_first.rb'
      assert_includes output, 'ran _tests/src/deep/test_second.rb'
      assert_equal ['partial=nil'], output.lines(chomp: true).grep(/partial=/)
    end
  end

  def test_named_files_run_alone_without_coverage_thresholds
    in_test_dir do |dir|
      write_test(dir, '_tests/test_first.rb')
      write_test(dir, '_tests/test_second.rb')

      output, status = run_bin_script(SCRIPT, dir, '_tests/test_second.rb')

      assert_predicate status, :success?, output
      refute_includes output, 'ran _tests/test_first.rb'
      assert_includes output, 'ran _tests/test_second.rb'
      assert_includes output, 'partial="1"'
    end
  end

  def test_a_failing_test_fails_the_run
    in_test_dir do |dir|
      write_test(dir, '_tests/test_first.rb')
      write_test(dir, '_tests/test_second.rb', body: 'flunk "broken behavior"')

      output, status = run_bin_script(SCRIPT, dir)

      refute_predicate status, :success?
      assert_includes output, 'broken behavior'
    end
  end

  def test_a_directory_with_no_test_files_fails
    in_test_dir do |dir|
      output, status = run_bin_script(SCRIPT, dir)

      refute_predicate status, :success?
      assert_includes output, 'no test files found'
    end
  end

  def test_a_missing_named_file_fails
    in_test_dir do |dir|
      output, status = run_bin_script(SCRIPT, dir, '_tests/test_absent.rb')

      refute_predicate status, :success?
      assert_includes output, 'no such test file: _tests/test_absent.rb'
    end
  end

  def test_a_file_that_defines_no_tests_fails
    in_test_dir do |dir|
      write_fixture(dir, '_tests/test_empty.rb', "class TestEmpty < Minitest::Test; end\n")

      output, status = run_bin_script(SCRIPT, dir, '_tests/test_empty.rb')

      refute_predicate status, :success?
      assert_includes output, 'no tests defined in _tests/test_empty.rb'
    end
  end

  private

  def in_test_dir
    in_fixture_dir do |dir|
      write_fixture(dir, '_tests/test_helper.rb', HELPER)
      yield dir
    end
  end

  # Writes a test class with one test, which prints its path and runs `body`.
  def write_test(dir, path, body: 'pass')
    class_name = File.basename(path, '.rb').split('_').map(&:capitalize).join
    write_fixture(dir, path, <<~RUBY)
      class #{class_name} < Minitest::Test
        def test_behavior
          puts 'ran #{path}'
          #{body}
        end
      end
    RUBY
  end
end
