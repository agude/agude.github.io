# frozen_string_literal: true

# Run Mutant on the subjects of one property suite.
#
#   ruby _bin/run_mutations.rb html
#   ruby _bin/run_mutations.rb html --tests examples
#
# With all tests, the run fails on a survivor that
# _tests/support/mutation_dispositions.yml does not list, and on a listed one
# that no longer survives. With example tests only, it lists the survivors.
#
# The case count is fixed. Mutant counts a test that exceeds its 5 s timeout as
# a kill, so more cases could score false kills.
require 'optparse'

CASES = '100'

ENV['MUTATION_SEED'] = '1'
ENV['MUTATION_TEST_TESTS'] = 'all'
parser = OptionParser.new do |options|
  options.banner = 'Usage: just test-mutations SUITE [options]'
  options.on('--tests SET', %w[all examples], 'all (default) or examples') { |set| ENV['MUTATION_TEST_TESTS'] = set }
  options.on('--seed N', Integer, 'Order of the tests (default 1)') { |seed| ENV['MUTATION_SEED'] = seed.to_s }
  options.on('--property-seed N', Integer, 'Inputs of the properties') { |seed| ENV['PROPERTY_SEED'] = seed.to_s }
end
begin
  parser.parse!
rescue OptionParser::ParseError => e
  abort "ERROR: #{e.message}\n#{parser}"
end
abort parser.to_s unless ARGV.length == 1

ENV['MUTATION_TEST_TARGET'] = ARGV.first
ENV['PROPERTY_CASES'] = CASES
exec('ruby', File.expand_path('../_tests/support/mutation_tests.rb', __dir__))
