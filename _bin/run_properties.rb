# frozen_string_literal: true

# Run the property tests of one suite from _tests/support/property_test_suites.rb.
#
#   ruby _bin/run_properties.rb html
#   ruby _bin/run_properties.rb html --profile discovery --stats
#   ruby _bin/run_properties.rb html --filter TEST --seed N --cases N
#
# The quick profile runs 100 cases for each property and discovery runs 1,000.
# A failing property prints the last form, which replays it. Each case depends
# on the cases before it, so --cases must include the failing one. --stats
# changes no inputs or results.
require 'optparse'
require_relative '../_tests/support/property_test_suites'

PROFILES = { 'quick' => 100, 'discovery' => 1000 }.freeze

profile = 'quick'
cases = nil
filter = nil
parser = OptionParser.new do |options|
  options.banner = 'Usage: just test-properties SUITE [options]'
  options.on('--profile NAME', PROFILES.keys, 'quick (default) or discovery') { |name| profile = name }
  options.on('--filter TEST', 'Run only the test method with this name') { |name| filter = name }
  options.on('--seed N', Integer, 'Replay the inputs of a failing run') { |seed| ENV['PROPERTY_SEED'] = seed.to_s }
  options.on('--cases N', Integer, 'Cases for each property') { |count| cases = count }
  options.on('--stats', 'Print case and interaction counts') { ENV['PROPERTY_STATS'] = '1' }
end
begin
  parser.parse!
rescue OptionParser::ParseError => e
  abort "ERROR: #{e.message}\n#{parser}"
end
abort parser.to_s unless ARGV.length == 1

target = ARGV.shift
suite = PropertyTestSuites.fetch(target)
ENV['PROPERTY_TARGET'] = target
ENV['PROPERTY_CASES'] = (cases || PROFILES.fetch(profile)).to_s

$LOAD_PATH.unshift(File.expand_path('../_tests', __dir__))
PropertyTestSuites.load_tests(suite)

# Minitest runs the loaded tests when this script exits, and reads ARGV then.
if filter
  names = Minitest::Runnable.runnables.flat_map { |runnable| runnable.methods_matching(/^test_/) }
  abort "ERROR: no test named #{filter} in the #{target} suite." unless names.include?(filter)
  ARGV.replace(['--include', filter])
end
