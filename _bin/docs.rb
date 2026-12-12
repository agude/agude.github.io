# frozen_string_literal: true

# Query the YARD documentation in the code.
#
#   ruby _bin/docs.rb index            # objects with a tag that .yardopts declares
#   ruby _bin/docs.rb index QUERY      # for example 'has_tag?(:gotcha)'
#   ruby _bin/docs.rb show OBJECT      # one object, with its custom tags
#
# `yard display` is not enough for `show`: it reads a cached registry, ignores
# .yardopts (so it omits the custom tags), and writes a page to doc/, which
# Jekyll then copies into _site/. Both commands here parse the source again.
require 'yard'

USAGE = 'Usage: ruby _bin/docs.rb index [QUERY] | show OBJECT'

def declared_tags_query
  tags = File.read('.yardopts').scan(/^--tag (\w+):/).flatten
  abort 'ERROR: .yardopts declares no custom tags.' if tags.empty?

  tags.map { |tag| "has_tag?(:#{tag})" }.join(' || ')
end

def show(path)
  YARD::CLI::Yardoc.run('--no-cache', '--no-output', '--no-stats', '-q')
  object = YARD::Registry.at(path) or abort "No YARD object: #{path}"
  puts object.format(format: :text)
end

case ARGV
in ['index'] then exec('yard', 'list', '--no-cache', '-q', '--query', declared_tags_query)
in ['index', query] then exec('yard', 'list', '--no-cache', '-q', '--query', query)
in ['show', object] then show(object)
else abort USAGE
end
