# frozen_string_literal: true

# Validate the HTML structure of the built site at ARGV[0] (default _site):
#   1. The site actually contains HTML (an empty build must not pass silently).
#   2. Every .html file starts with <!DOCTYPE (a missing doctype usually
#      means a broken layout chain, an empty file, or corrupted front
#      matter).
#   3. No file starts with a raw front-matter delimiter (--- at the very
#      start means Jekyll shipped unprocessed front matter). --- inside
#      code blocks is legitimate content and is not checked.

site_dir = ARGV.fetch(0, '_site')
html_files = Dir.glob(File.join(site_dir, '**/*.html'), File::FNM_DOTMATCH)
abort "ERROR: no HTML files found under #{site_dir}/ — did the build run?" if html_files.empty?

puts "Checking #{html_files.length} HTML files for structure problems..."

# An empty file has no first line, so to_s reports it as a missing doctype.
first_lines = html_files.to_h { |path| [path, File.open(path, &:gets).to_s.chomp] }
raw_front_matter = first_lines.select { |_path, line| line == '---' }.keys
missing_doctype = first_lines.reject { |_path, line| line == '---' || line.start_with?('<!DOCTYPE') }.keys

if missing_doctype.any?
  puts 'ERROR: The following files are missing <!DOCTYPE html>:', missing_doctype
  puts 'This usually indicates a broken layout chain or corrupted front matter.'
end

puts 'ERROR: Raw front matter delimiters found at start of HTML files:', raw_front_matter if raw_front_matter.any?

exit 1 if missing_doctype.any? || raw_front_matter.any?

puts 'All HTML structure checks passed.'
