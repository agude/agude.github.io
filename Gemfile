# frozen_string_literal: true

# Gemfile
source 'https://rubygems.org'

# Specify Jekyll version 4.x
gem 'jekyll', '~> 4.3'

# Add plugins explicitly since we are not using the github-pages gem
gem 'jekyll-feed', '~> 0.18.0'
gem 'jekyll-redirect-from', '~> 0.17.0'
gem 'jekyll-sitemap', '~> 1.4.0'

# Required for `jekyll serve` in Ruby 3+
gem 'webrick', '~> 1.9'

# Required by Jekyll/deps, will be default gem later
gem 'logger', '~> 1.7'

# For parsing HTML in custom plugins
gem 'nokogiri', '~> 1.19'

# Raster image sizes (and EXIF orientation) for <img> width/height
gem 'fastimage', '~> 2.4'

# Front matter schemas (_plugins/schemas/)
gem 'json_schemer', '~> 2.4'

# Tests
group :development, :test do
  gem 'html-proofer', '~> 5.2'
  gem 'minitest', '~> 6.0'
  gem 'minitest-mock', '~> 5.27'
  gem 'mutant-minitest', '~> 0.17.0'
  gem 'prop_check', '~> 1.0'
  gem 'rake', '~> 13.0' # For creating command-line tasks
  gem 'rubocop', '~> 1.92' # For Ruby linting
  gem 'simplecov', '~> 1.3' # For code coverage
  gem 'simplecov-json', '~> 0.2.3' # For generating JSON coverage reports
  gem 'yard', '~> 0.9' # For querying/displaying code-resident docs
end
