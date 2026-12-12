# frozen_string_literal: true

require_relative '../test_helper'

# Meta-guard for the site checkers in _bin/: a checker that nothing tests looks
# like coverage and may catch nothing. _scripts/tests/test_just.py shows that
# CI runs every checker, by running the workflow's recipes.
class TestBinScriptsAreWiredUp < Minitest::Test
  REPO_ROOT = File.expand_path('../..', __dir__)

  # check_built.sh runs the other checkers, and developers run it on macOS's
  # Bash 3.2. Its tests run on the host, not in the test container.
  HOST_TESTS = { 'check_built.sh' => '_scripts/tests/test_check_built.py' }.freeze

  def test_every_checker_has_a_test_file
    scripts = Dir.glob(File.join(REPO_ROOT, '_bin/check_*')).map { |path| File.basename(path) }
    refute_empty scripts

    missing = scripts.reject do |script|
      test_file = HOST_TESTS.fetch(script) { "_tests/bin/test_#{File.basename(script, '.*')}.rb" }
      File.exist?(File.join(REPO_ROOT, test_file))
    end

    assert_empty missing, "_bin checkers with no test file:\n  #{missing.join("\n  ")}"
  end
end
