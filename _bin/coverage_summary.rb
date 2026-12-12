# frozen_string_literal: true

# Summarize the lines and branches that the Ruby tests did not run.
#
# Reads _coverage/coverage.json, which SimpleCov writes when COVERAGE is set.
# Prints every file under _plugins/ and _bin/ with an uncovered line or an
# uncovered branch, and writes the same text to _coverage/coverage_summary.txt.
# A file can run every line and still skip a branch, so line coverage alone
# does not decide whether a file is listed.
require 'json'

REPORT = '_coverage/coverage.json'
SUMMARY = '_coverage/coverage_summary.txt'
SOURCE_DIRS = %w[_plugins/ _bin/].freeze

# Groups line numbers into ranges: [2, 3, 4, 8] -> ["2-4", "8"].
def line_ranges(numbers)
  numbers.slice_when { |before, after| after != before + 1 }.map do |range|
    range.length > 2 ? "#{range.first}-#{range.last}" : range.join(', ')
  end
end

# SimpleCov names a branch '[:if, 0, 36, 6, 36, 79]' (type, id, start line,
# ...) and maps it to its paths, named the same way, with their hit counts.
# A type that is not a plain word is quoted: '[:"&.", 0, 10, ...]'.
BRANCH_NAME = /\A\[:"?(?<type>[^",]+)"?, \d+, (?<line>\d+),/

def uncovered_branches(branches)
  branches.flat_map do |branch, paths|
    name = BRANCH_NAME.match(branch)
    paths.select { |_path, count| count.zero? }.keys.map do |path|
      "#{name[:type]} on line #{name[:line]}: '#{path[BRANCH_NAME, :type]}' path not taken."
    end
  end
end

def bullet_list(heading, items)
  items.empty? ? [] : ["  #{heading}:", *items.map { |item| "  - #{item}" }]
end

def file_section(path, file)
  lines = file.dig('coverage', 'lines')
  uncovered_lines = lines.each_index.select { |index| lines[index]&.zero? }.map(&:succ)
  branches = uncovered_branches(file.dig('coverage', 'branches') || {})
  return if uncovered_lines.empty? && branches.empty?

  section = ["File: #{path} (Line coverage: #{file['covered_percent'].round(2)}%)"]
  section += bullet_list('Uncovered Lines', line_ranges(uncovered_lines))
  section += bullet_list('Uncovered Branches', branches)
  section.join("\n")
end

abort "ERROR: #{REPORT} not found. Run the tests with COVERAGE=1 first." unless File.file?(REPORT)

files = JSON.parse(File.read(REPORT)).fetch('files')
            .to_h { |file| [file['filename'].delete_prefix("#{Dir.pwd}/"), file] }
            .select { |path, _file| path.start_with?(*SOURCE_DIRS) }
abort "ERROR: #{REPORT} covers no files under #{SOURCE_DIRS.join(' or ')}." if files.empty?

sections = files.sort.filter_map { |path, file| file_section(path, file) }
summary = if sections.empty?
            'Every line and branch is covered.'
          else
            ['Coverage Summary:', *sections].join("\n\n")
          end

File.write(SUMMARY, "#{summary}\n")
puts summary
