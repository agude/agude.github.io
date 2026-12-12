# frozen_string_literal: true

# Run the Ruby tests. CI and every Make test target call this script.
#
#   ruby _bin/run_tests.rb            # every _tests/**/test_*.rb
#   ruby _bin/run_tests.rb FILE...    # only the named files
#
# A run of named files loads only part of the plugin code, so it sets
# COVERAGE_PARTIAL and test_helper.rb skips the coverage thresholds.
# A selection that contains no tests fails, because it would otherwise pass
# without checking anything.

HELPER = '_tests/test_helper.rb'

named_files = ARGV.dup
# Minitest parses whatever is left in ARGV as its own options.
ARGV.clear

test_files = named_files.empty? ? Dir.glob('_tests/**/test_*.rb') - [HELPER] : named_files
abort 'ERROR: no test files found under _tests/.' if test_files.empty?

missing_files = test_files.reject { |path| File.file?(path) }
abort "ERROR: no such test file: #{missing_files.join(', ')}" if missing_files.any?

ENV['COVERAGE_PARTIAL'] = '1' if named_files.any?

puts "Running #{test_files.length} test files..."
$LOAD_PATH.unshift(File.expand_path('_tests'), File.expand_path('_plugins'))
require 'test_helper'
test_files.each { |path| load path }

# Minitest runs the loaded tests when this script exits.
test_count = Minitest::Runnable.runnables.sum { |runnable| runnable.methods_matching(/^test_/).length }
abort "ERROR: no tests defined in #{test_files.join(', ')}" if test_count.zero?
