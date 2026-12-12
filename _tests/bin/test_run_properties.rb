# frozen_string_literal: true

require 'shellwords'
require_relative '../test_helper'
require_relative 'bin_script_helper'

# Covers _bin/run_properties.rb. Each test runs the script in a copy of the
# property support files, with one extra suite whose property fails for some
# inputs, so the replay command is proved by running it.
class TestRunProperties < Minitest::Test
  include BinScriptHelper

  SUPPORT = %w[_bin/run_properties.rb _tests/support/property_test.rb _tests/support/property_test_suites.rb].freeze
  PROPERTY = <<~RUBY
    require 'minitest/autorun'
    require_relative 'support/property_test'

    class TestFixture < Minitest::Test
      include PropertyTestSupport

      def test_small_numbers
        check_property(PropCheck::Generators.choose(0..1000), seed: 1) do |number|
          puts "case"
          assert_operator number, :<, 950
        end
      end

      def test_other
        puts 'ran test_other'
      end
    end
  RUBY

  def test_the_printed_command_replays_the_failure
    in_property_dir do |dir|
      output, status = run_properties(dir, 'fixture')
      refute_predicate status, :success?, output
      command = output[/^just test-properties .*$/]
      refute_nil command, output

      replay, status = run_properties(dir, *Shellwords.split(command).drop(2))

      refute_predicate status, :success?, replay
      assert_equal failure(output), failure(replay)
      assert_equal command, replay[/^just test-properties .*$/]
      refute_includes replay, 'ran test_other'
    end
  end

  def test_replaying_one_case_fewer_passes
    in_property_dir do |dir|
      output, = run_properties(dir, 'fixture')
      arguments = Shellwords.split(output[/^just test-properties .*$/]).drop(2)
      arguments[-1] = (arguments.last.to_i - 1).to_s

      replay, status = run_properties(dir, *arguments)

      assert_predicate status, :success?, replay
    end
  end

  def test_profiles_set_the_number_of_cases
    in_property_dir(PROPERTY.sub('950', '2000')) do |dir|
      { [] => 100, %w[--profile discovery] => 1000, %w[--cases 7] => 7 }.each do |options, cases|
        output, status = run_properties(dir, 'fixture', *options)

        assert_predicate status, :success?, output
        assert_equal cases, output.scan(/case$/).length
      end
    end
  end

  def test_bad_arguments_fail
    in_property_dir do |dir|
      [
        [], %w[absent], %w[fixture extra], %w[fixture --profile slow], %w[fixture --seed x], %w[fixture --filter test_absent],
      ].each do |arguments|
        output, status = run_properties(dir, *arguments)

        refute_predicate status, :success?, "#{arguments} passed:\n#{output}"
        refute_includes output, "case\n"
      end
    end
  end

  private

  def in_property_dir(property = PROPERTY)
    in_fixture_dir do |dir|
      SUPPORT.each { |path| write_fixture(dir, path, File.read(File.join(REPO_ROOT, path))) }
      suites = File.join(dir, '_tests/support/property_test_suites.rb')
      fixture = "SUITES = {\n    'fixture' => { 'test_fixture' => { 'TestFixture' => [] } },"
      File.write(suites, File.read(suites).sub('SUITES = {', fixture))
      write_fixture(dir, '_tests/test_fixture.rb', property)
      yield dir
    end
  end

  def run_properties(dir, *)
    clean = ENV.keys.grep(/\APROPERTY_/).to_h { |name| [name, nil] }
    Open3.capture2e(clean, RbConfig.ruby, File.join(dir, '_bin/run_properties.rb'), *, chdir: dir)
  end

  def failure(output)
    output[/Expected \d+ to be < 950/]
  end
end
