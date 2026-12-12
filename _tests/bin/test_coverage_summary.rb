# frozen_string_literal: true

require 'json'
require_relative '../test_helper'
require_relative 'bin_script_helper'

# Covers _bin/coverage_summary.rb, which lists what the Ruby tests did not run.
class TestCoverageSummary < Minitest::Test
  include BinScriptHelper

  SCRIPT = 'coverage_summary.rb'
  MISSED_ELSE = { '[:if, 0, 2, 4, 5, 7]' => { '[:then, 1, 3, 6, 3, 9]' => 4, '[:else, 2, 5, 6, 5, 9]' => 0 } }.freeze

  def test_lists_a_missed_branch_in_a_file_whose_lines_are_all_covered
    output, status = summarize('_plugins/src/a.rb' => { lines: [1, nil, 4], branches: MISSED_ELSE })

    assert_predicate status, :success?, output
    assert_equal <<~TEXT, output
      Measured 1 files. Scripts that tests run as subprocesses are not measured.

      Files with gaps:

      File: _plugins/src/a.rb (Line coverage: 100.0%)
        Uncovered Branches:
        - if on line 2: 'else' path not taken.
    TEXT
  end

  def test_names_safe_navigation_branches
    branches = { '[:"&.", 0, 10, 4, 10, 20]' => { '[:then, 1, 10, 4, 10, 20]' => 3, '[:else, 2, 10, 4, 10, 20]' => 0 } }
    output, = summarize('_plugins/src/a.rb' => { lines: [1], branches: branches })

    assert_includes output, "- &. on line 10: 'else' path not taken."
  end

  def test_groups_consecutive_uncovered_lines
    output, = summarize('_plugins/src/a.rb' => { lines: [1, 0, 0, 0, nil, 0, 1, 0, 0] })

    assert_equal <<~TEXT, output
      Measured 1 files. Scripts that tests run as subprocesses are not measured.

      Files with gaps:

      File: _plugins/src/a.rb (Line coverage: 25.0%)
        Uncovered Lines:
        - 2-4
        - 6
        - 8, 9
    TEXT
  end

  def test_lists_site_checkers_and_omits_covered_files
    output, = summarize(
      '_plugins/src/covered.rb' => { lines: [1] },
      '_plugins/src/b.rb' => { lines: [0] },
      '_bin/a.rb' => { lines: [0] },
    )

    assert_equal %w[_bin/a.rb _plugins/src/b.rb], output.scan(/^File: (\S+)/).flatten
  end

  def test_reports_full_coverage
    output, status = summarize('_plugins/src/a.rb' => { lines: [1, nil] })

    assert_predicate status, :success?, output
    assert_includes output, 'Every measured line and branch is covered.'
  end

  def test_a_missing_report_fails
    in_fixture_dir do |dir|
      output, status = run_bin_script(SCRIPT, dir)

      refute_predicate status, :success?
      assert_includes output, '_coverage/coverage.json not found'
    end
  end

  def test_a_report_without_source_files_fails
    output, status = summarize({})

    refute_predicate status, :success?
    assert_includes output, 'covers no files'
  end

  private

  # Runs the script on a SimpleCov report of `files` and checks that it saves
  # the text it prints. Returns [output, status].
  def summarize(files)
    in_fixture_dir do |dir|
      # SimpleCov records absolute paths; resolve symlinks as Dir.pwd does.
      root = File.realpath(dir)
      report = files.map { |path, coverage| report_entry("#{root}/#{path}", **coverage) }
      write_fixture(dir, '_coverage/coverage.json', JSON.generate('files' => report))

      output, status = run_bin_script(SCRIPT, dir)
      assert_equal output, File.read(File.join(dir, '_coverage/coverage_summary.txt')) if status.success?
      [output, status]
    end
  end

  def report_entry(filename, lines:, branches: {})
    executable = lines.compact
    {
      'filename' => filename,
      'covered_percent' => 100.0 * executable.count(&:positive?) / executable.length,
      'coverage' => { 'lines' => lines, 'branches' => branches },
    }
  end
end
