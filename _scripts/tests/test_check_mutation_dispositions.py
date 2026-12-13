"""Tests for ci/check_mutation_dispositions.py."""

import json
from pathlib import Path

import pytest
import yaml
from check_mutation_dispositions import (
    EXIT_FAIL,
    EXIT_PASS,
    EXIT_UNUSABLE,
    UnusableInput,
    check,
    load_dispositions,
    main,
    parse_results,
)

SCRIPTS = Path(__file__).resolve().parents[1]
F = "blog.atproto.publish.x_sync"
G = "blog.atproto._admin.x_sync"


def entry(mutant: str, disposition: str = "equivalent") -> dict:
    return {"mutant": mutant, "mutation": "m", "disposition": disposition, "reason": "r"}


def run_check(statuses, *, hashes=None, functions=None, listed=()):
    hashes = {F: "h1", G: "h2"} if hashes is None else hashes
    functions = {F: "h1"} if functions is None else functions
    return check(statuses, hashes, functions, {m: entry(m) for m in listed})


class TestParseResults:
    def test_reads_indented_name_status_lines(self) -> None:
        text = f"    {F}__mutmut_1: killed\n    {F}__mutmut_2: not checked\nnoise\n"

        assert parse_results(text) == {f"{F}__mutmut_1": "killed", f"{F}__mutmut_2": "not checked"}

    def test_empty_output_is_unusable(self) -> None:
        with pytest.raises(UnusableInput):
            parse_results("")


class TestCheck:
    def test_listed_survivors_pass(self) -> None:
        report = run_check(
            {f"{F}__mutmut_1": "killed", f"{F}__mutmut_2": "survived"}, listed=[f"{F}__mutmut_2"]
        )

        assert report.errors == []

    def test_unlisted_survivor_fails(self) -> None:
        report = run_check({f"{F}__mutmut_1": "survived"})

        assert report.errors == [f"UNLISTED SURVIVOR {F}__mutmut_1"]

    def test_listed_mutant_that_is_now_killed_is_stale(self) -> None:
        report = run_check({f"{F}__mutmut_1": "killed"}, listed=[f"{F}__mutmut_1"])

        assert report.errors == [f"STALE DISPOSITION {F}__mutmut_1: status is killed"]

    def test_listed_mutant_that_no_longer_exists_is_stale(self) -> None:
        report = run_check({f"{F}__mutmut_1": "killed"}, listed=[f"{F}__mutmut_9"])

        assert report.errors == [f"STALE DISPOSITION {F}__mutmut_9: status is absent"]

    def test_changed_source_hash_fails(self) -> None:
        report = run_check({f"{F}__mutmut_1": "killed"}, hashes={F: "new"})

        assert len(report.errors) == 1
        assert report.errors[0].startswith(f"SOURCE CHANGED {F}")

    def test_partly_run_function_fails(self) -> None:
        report = run_check({f"{F}__mutmut_1": "killed", f"{F}__mutmut_2": "not checked"})

        assert report.errors == [f"PARTIAL RUN {F}: 1 of 2 mutants not checked"]

    def test_function_not_run_is_skipped(self) -> None:
        report = run_check({f"{F}__mutmut_1": "not checked", f"{G}__mutmut_1": "killed"})

        assert report.errors == []
        assert f"not run, skipped: {F}" in report.notes

    def test_gated_function_without_mutants_fails(self) -> None:
        report = run_check({f"{G}__mutmut_1": "killed"})

        assert report.errors == [f"GATED FUNCTION HAS NO MUTANTS {F}"]

    def test_survivor_in_an_ungated_function_fails(self) -> None:
        report = run_check({f"{F}__mutmut_1": "killed", f"{G}__mutmut_1": "survived"})

        assert report.errors == [f"UNTRIAGED SURVIVOR {G}__mutmut_1: its function is not gated"]

    def test_killed_mutants_in_an_ungated_function_pass(self) -> None:
        report = run_check({f"{F}__mutmut_1": "killed", f"{G}__mutmut_1": "killed"})

        assert report.errors == []

    def test_timeout_is_noted_not_failed(self) -> None:
        report = run_check({f"{F}__mutmut_1": "timeout"})

        assert report.errors == []
        assert f"timed out (not gated): {F}__mutmut_1" in report.notes


class TestLoadDispositions:
    def write(self, tmp_path: Path, data) -> Path:
        path = tmp_path / "d.yml"
        path.write_text(yaml.safe_dump(data))
        return path

    def test_rejects_unknown_disposition(self, tmp_path: Path) -> None:
        data = {"functions": {F: "h"}, "survivors": [entry(f"{F}__mutmut_1", "maybe")]}

        with pytest.raises(UnusableInput, match="disposition"):
            load_dispositions(self.write(tmp_path, data))

    def test_rejects_duplicate_entries(self, tmp_path: Path) -> None:
        data = {"functions": {F: "h"}, "survivors": [entry(f"{F}__mutmut_1")] * 2}

        with pytest.raises(UnusableInput, match="twice"):
            load_dispositions(self.write(tmp_path, data))

    def test_rejects_entry_for_ungated_function(self, tmp_path: Path) -> None:
        data = {"functions": {F: "h"}, "survivors": [entry(f"{G}__mutmut_1")]}

        with pytest.raises(UnusableInput, match="not under `functions`"):
            load_dispositions(self.write(tmp_path, data))

    def test_rejects_missing_reason(self, tmp_path: Path) -> None:
        bad = entry(f"{F}__mutmut_1") | {"reason": " "}
        data = {"functions": {F: "h"}, "survivors": [bad]}

        with pytest.raises(UnusableInput, match="no reason"):
            load_dispositions(self.write(tmp_path, data))

    def test_repository_file_loads(self) -> None:
        functions, entries = load_dispositions(SCRIPTS / "tests" / "mutation_dispositions.yml")

        assert "blog.atproto.publish.x_sync_documents" in functions
        assert entries


class TestMain:
    def files(self, tmp_path: Path, status: str) -> list[str]:
        """Two mutated modules that each have a function with the same name."""
        results = tmp_path / "results.txt"
        results.write_text(f"    {F}__mutmut_1: {status}\n    {G}__mutmut_1: killed\n")
        for function in (F, G):
            meta = self.meta(tmp_path, function)
            meta.parent.mkdir(parents=True, exist_ok=True)
            meta.write_text(json.dumps({"hash_by_function_name": {"x_sync": function}}))
        dispositions = tmp_path / "d.yml"
        dispositions.write_text(yaml.safe_dump({"functions": {F: F, G: G}, "survivors": []}))
        return [
            *("--results", str(results)),
            *("--mutated-source", str(tmp_path / "src")),
            *("--dispositions", str(dispositions)),
        ]

    def meta(self, tmp_path: Path, function: str) -> Path:
        module = function.rpartition(".")[0]
        return tmp_path / "src" / (module.replace(".", "/") + ".py.meta")

    def test_passes(self, tmp_path: Path, capsys) -> None:
        assert main(self.files(tmp_path, "killed")) == EXIT_PASS
        assert "PASSED" in capsys.readouterr().out

    def test_fails_on_unlisted_survivor(self, tmp_path: Path, capsys) -> None:
        assert main(self.files(tmp_path, "survived")) == EXIT_FAIL
        assert f"UNLISTED SURVIVOR {F}__mutmut_1" in capsys.readouterr().out

    @pytest.mark.parametrize("function", [F, G])
    def test_fails_when_either_module_changed(self, tmp_path: Path, capsys, function: str) -> None:
        arguments = self.files(tmp_path, "killed")
        self.meta(tmp_path, function).write_text('{"hash_by_function_name": {"x_sync": "new"}}')

        assert main(arguments) == EXIT_FAIL
        assert f"SOURCE CHANGED {function}" in capsys.readouterr().out

    @pytest.mark.parametrize("function", [F, G])
    def test_a_module_without_metadata_is_unusable(self, tmp_path: Path, function: str) -> None:
        arguments = self.files(tmp_path, "killed")
        self.meta(tmp_path, function).unlink()

        assert main(arguments) == EXIT_UNUSABLE
