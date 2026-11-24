"""Measure production builds and incremental Jekyll serve rebuilds."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

POLL_INTERVAL_SECONDS = 0.005
BUILD_TIMEOUT_SECONDS = 240
SERVE_TIMEOUT_SECONDS = 240
STABILITY_SECONDS = 1.0
POST_SOURCE = Path("_posts/2016-03-09-lab41_python2vec.md")
POST_OUTPUT = Path("_site/blog/lab41-python2vec/index.html")
BOOK_SOURCE = Path("_books/neuromancer.md")
BOOK_OUTPUT = Path("_site/books/neuromancer/index.html")
SASS_SOURCE = Path("_sass/_variables.scss")
SASS_OUTPUT = Path("_site/assets/css/main.css")
LAYOUT_SOURCE = Path("_layouts/post.html")
LAYOUT_OUTPUT = POST_OUTPUT
SERVE_EDITS = (
    ("serve_post", POST_SOURCE, POST_OUTPUT),
    ("serve_book", BOOK_SOURCE, BOOK_OUTPUT),
    ("serve_sass", SASS_SOURCE, SASS_OUTPUT),
    ("serve_layout", LAYOUT_SOURCE, LAYOUT_OUTPUT),
)
PROFILE_HEADER = re.compile(
    r"Filename\s*(?:\|\s*)?Count\s*(?:\|\s*)?Bytes\s*(?:\|\s*)?Time",
    re.IGNORECASE,
)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--ref", default="")
    parser.add_argument("--image", required=True)
    parser.add_argument("--mount", required=True)
    parser.add_argument("--uid", required=True)
    parser.add_argument("--gid", required=True)
    parser.add_argument("--profile-only", action="store_true")
    arguments = parser.parse_args()
    if arguments.runs < 1:
        parser.error("--runs must be at least 1")
    return arguments


def find_repository_root() -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        check=True,
        capture_output=True,
        text=True,
    )
    return Path(result.stdout.strip())


def extract_git_archive(repository: Path, ref: str, destination: Path) -> None:
    destination.mkdir(parents=True)
    with subprocess.Popen(
        ["git", "archive", "--format=tar", ref],
        cwd=repository,
        stdout=subprocess.PIPE,
    ) as archive:
        assert archive.stdout is not None
        with tarfile.open(fileobj=archive.stdout, mode="r|") as files:
            files.extractall(destination, filter="data")
        return_code = archive.wait()
    if return_code:
        raise subprocess.CalledProcessError(return_code, ["git", "archive", ref])


def choose_source_tree(repository: Path, ref: str) -> tuple[Path, str, Callable[[], None]]:
    if not ref:
        return repository, "working-tree", lambda: None

    scratch = tempfile.TemporaryDirectory(prefix="jekyll-bench-")
    archive_root = Path(scratch.name) / "source"
    try:
        extract_git_archive(repository, ref, archive_root)
    except Exception:
        scratch.cleanup()
        raise
    return archive_root, ref, scratch.cleanup


def docker_base_command(
    source_root: Path,
    image: str,
    mount: str,
    user_id: str,
    group_id: str,
) -> list[str]:
    return [
        "docker",
        "run",
        "--rm",
        "--user",
        f"{user_id}:{group_id}",
        "-e",
        "HOME=/tmp",
        "-v",
        f"{source_root}:{mount}",
        "-w",
        mount,
        image,
    ]


def elapsed_command(
    command: list[str],
    *,
    environment: dict[str, str] | None = None,
    timeout: int = BUILD_TIMEOUT_SECONDS,
) -> tuple[float, str]:
    started = time.monotonic()
    result = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        env=environment,
        timeout=timeout,
    )
    elapsed = time.monotonic() - started
    output = result.stdout + result.stderr
    if result.returncode:
        tail = "\n".join(output.splitlines()[-35:])
        raise RuntimeError(f"Docker command failed ({result.returncode}):\n{tail}")

    return elapsed, output


def prepare_empty_build_state(source_root: Path, report_path: Path) -> None:
    report_artifacts = [report_path, *report_path.parent.glob("bench-profile-*.txt")]
    preserved_artifacts = {path: path.read_bytes() for path in report_artifacts if path.is_file()}
    shutil.rmtree(source_root / ".jekyll-cache", ignore_errors=True)
    (source_root / ".jekyll-cache").mkdir(parents=True)
    for path, contents in preserved_artifacts.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)
    shutil.rmtree(source_root / "_site", ignore_errors=True)
    (source_root / ".jekyll-metadata").unlink(missing_ok=True)
    sass_cache = source_root / ".sass-cache"
    shutil.rmtree(sass_cache, ignore_errors=True)


def write_cache_config(source_root: Path, mode: str) -> None:
    cache_config = source_root / ".jekyll-cache" / f"{mode}.yml"
    cache_config.write_text(f"cache_dir: .jekyll-cache/{mode}\n")


def production_build(
    source_root: Path,
    arguments: argparse.Namespace,
    *,
    profile: bool = False,
) -> tuple[float, str]:
    write_cache_config(source_root, "production")
    jekyll_command = ["bundle", "exec", "jekyll", "build"]
    if profile:
        jekyll_command.append("--profile")
    jekyll_command.extend(["--config", "_config.yml,.jekyll-cache/production.yml"])
    environment = os.environ.copy()
    environment["JEKYLL_ENV"] = "production"
    docker_command = docker_base_command(
        source_root,
        arguments.image,
        arguments.mount,
        arguments.uid,
        arguments.gid,
    )
    image_index = docker_command.index(arguments.image)
    docker_command[image_index:image_index] = ["-e", "JEKYLL_ENV=production"]
    return elapsed_command(
        docker_command + jekyll_command,
        environment=environment,
    )


def available_port(start: int) -> int:
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
            try:
                listener.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"No free port in range {start}-{start + 49}")


def wait_for_server(url: str, process: subprocess.Popen, log_path: Path) -> None:
    deadline = time.monotonic() + SERVE_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Jekyll serve exited during startup:\n{tail_file(log_path)}")
        try:
            from urllib.request import urlopen

            with urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f"Jekyll serve did not answer {url}:\n{tail_file(log_path)}")


def tail_file(path: Path, line_count: int = 35) -> str:
    if not path.exists():
        return "<no serve log>"
    return "\n".join(path.read_text(errors="replace").splitlines()[-line_count:])


def start_serve(
    source_root: Path,
    arguments: argparse.Namespace,
    log_path: Path,
) -> tuple[subprocess.Popen, TextIO, str, str]:
    write_cache_config(source_root, "serve")
    host_port = available_port(4001)
    livereload_port = available_port(35730)
    container_name = f"jekyll-bench-{uuid.uuid4().hex[:10]}"
    command = docker_base_command(
        source_root,
        arguments.image,
        arguments.mount,
        arguments.uid,
        arguments.gid,
    )
    docker_options = [
        "--name",
        container_name,
        "-p",
        f"127.0.0.1:{host_port}:4000",
        "-p",
        f"127.0.0.1:{livereload_port}:{livereload_port}",
        "-e",
        "JEKYLL_ENV=docker",
    ]
    image_index = command.index(arguments.image)
    command[image_index:image_index] = docker_options
    command.extend(
        [
            "bundle",
            "exec",
            "jekyll",
            "serve",
            "--config",
            "_config.yml,_config_docker.yml,.jekyll-cache/serve.yml",
            "--watch",
            "--incremental",
            "--livereload",
            "--livereload-port",
            str(livereload_port),
        ]
    )
    log_stream = log_path.open("w+")
    process = subprocess.Popen(command, stdout=log_stream, stderr=subprocess.STDOUT, text=True)
    return process, log_stream, container_name, f"http://127.0.0.1:{host_port}/"


def wait_for_mtime_change(path: Path, previous_mtime_ns: int, timeout: int) -> int:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        current_mtime_ns = path.stat().st_mtime_ns
        if current_mtime_ns != previous_mtime_ns:
            return current_mtime_ns
        time.sleep(POLL_INTERVAL_SECONDS)
    raise TimeoutError(f"Output mtime did not change for {path}")


def set_old_output_mtime(path: Path) -> int:
    current = path.stat()
    os.utime(path, ns=(current.st_atime_ns, 1))
    return path.stat().st_mtime_ns


def wait_for_stability(path: Path, log_path: Path) -> None:
    stable_since = time.monotonic()
    previous_output = path.stat().st_mtime_ns
    previous_log = log_path.stat().st_size if log_path.exists() else 0
    while time.monotonic() - stable_since < STABILITY_SECONDS:
        time.sleep(0.1)
        current_output = path.stat().st_mtime_ns
        current_log = log_path.stat().st_size if log_path.exists() else 0
        if (current_output, current_log) != (previous_output, previous_log):
            previous_output = current_output
            previous_log = current_log
            stable_since = time.monotonic()


def append_comment(path: Path, comment: str) -> None:
    original = path.read_bytes()
    with path.open("ab") as source:
        if original and not original.endswith(b"\n"):
            source.write(b"\n")
        source.write(comment.encode())
        source.write(b"\n")
        source.flush()
        os.fsync(source.fileno())


def restore_source(path: Path, original: bytes) -> None:
    with path.open("wb") as source:
        source.write(original)
        source.flush()
        os.fsync(source.fileno())


def measure_serve_edit(
    label: str,
    source: Path,
    output: Path,
    source_root: Path,
    log_path: Path,
) -> float:
    source_path = source_root / source
    output_path = source_root / output
    if not source_path.is_file() or not output_path.is_file():
        raise FileNotFoundError(
            f"Missing serve timing input or output: {source_path} -> {output_path}"
        )

    original = source_path.read_bytes()
    old_mtime_ns = set_old_output_mtime(output_path)
    try:
        append_comment(
            source_path,
            f"<!-- bench {label} -->" if source.suffix in {".md", ".html"} else f"// bench {label}",
        )
        written_at = time.monotonic_ns()
        wait_for_mtime_change(output_path, old_mtime_ns, SERVE_TIMEOUT_SECONDS)
        elapsed = (time.monotonic_ns() - written_at) / 1_000_000_000
        wait_for_stability(output_path, log_path)
    finally:
        old_mtime_ns = set_old_output_mtime(output_path)
        restore_source(source_path, original)
        wait_for_mtime_change(output_path, old_mtime_ns, SERVE_TIMEOUT_SECONDS)
        wait_for_stability(output_path, log_path)
    return elapsed


def stop_serve(process: subprocess.Popen, container_name: str, log_stream: TextIO) -> None:
    if process.poll() is None:
        subprocess.run(
            ["docker", "stop", "--time", "5", container_name], check=False, capture_output=True
        )
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    log_stream.close()


def serve_measurements(
    source_root: Path,
    arguments: argparse.Namespace,
    run_number: int,
    record: Callable[[str, int, float], None],
) -> None:
    shutil.rmtree(source_root / "_site", ignore_errors=True)
    (source_root / ".jekyll-metadata").unlink(missing_ok=True)
    log_path = source_root / ".jekyll-cache" / f"serve-run-{run_number}.log"
    process, log_stream, container_name, url = start_serve(source_root, arguments, log_path)
    try:
        wait_for_server(url, process, log_path)
        post_output = source_root / POST_OUTPUT
        if not post_output.exists():
            raise FileNotFoundError(f"Expected post output is missing: {post_output}")
        for phase, source, output in SERVE_EDITS:
            elapsed = measure_serve_edit(
                phase,
                source,
                output,
                source_root,
                log_path,
            )
            record(phase, run_number, elapsed)
            print(f"Completed {phase} run {run_number}: {elapsed:.3f} s", flush=True)
            if process.poll() is not None:
                raise RuntimeError(f"Jekyll serve exited during edits:\n{tail_file(log_path)}")
    finally:
        stop_serve(process, container_name, log_stream)


def profile_rows(output: str) -> list[str]:
    lines = output.splitlines()
    for index, line in enumerate(lines):
        if PROFILE_HEADER.search(line):
            rows = [line.rstrip()]
            for row in lines[index + 1 :]:
                if not row.strip():
                    if len(rows) > 1:
                        break
                    continue
                if set(row.strip()) <= {"-", "+", "|"}:
                    continue
                rows.append(row.rstrip())
                if len(rows) == 21:
                    break
            return rows
    return [line.rstrip() for line in lines if "Profile:" in line or "Liquid" in line][-20:]


def profile_report_path(report_path: Path, ref_name: str) -> Path:
    safe_ref = re.sub(r"[^A-Za-z0-9_.-]", "_", ref_name)
    return report_path.with_name(f"bench-profile-{safe_ref}.txt")


def save_profile_report(report_path: Path, ref_name: str, profile: list[str]) -> None:
    destination = profile_report_path(report_path, ref_name)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(profile) + "\n")


def record_tsv_row(
    report_path: Path,
    ref_name: str,
    phase: str,
    run_number: int,
    seconds: float,
    *,
    is_first_row: bool,
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    row = f"{ref_name}\t{phase}\t{run_number}\t{seconds:.6f}"
    if is_first_row and not report_path.exists():
        report_path.write_text("ref\tphase\trun\tseconds\n")
    with report_path.open("a") as report:
        report.write(f"{row}\n")
    print(row, flush=True)


def print_summary(ref_name: str, measurements: dict[str, list[float]], profile: list[str]) -> None:
    print(f"\nSummary for {ref_name} (seconds; median [min, max])")
    print("phase\tmedian\tmin\tmax")
    for phase, seconds in measurements.items():
        ordered = sorted(seconds)
        middle = len(ordered) // 2
        median = (
            ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) / 2
        )
        print(f"{phase}\t{median:.3f}\t{ordered[0]:.3f}\t{ordered[-1]:.3f}")
    print("\nJekyll --profile table, warm build:")
    if profile:
        print("\n".join(profile[:21]))
    else:
        print("No profile table was found in Jekyll output.")
    print(
        "\nServe mtime detection noise floor: "
        f"{POLL_INTERVAL_SECONDS * 1000:.0f} ms polling; output mtime was reset to an old "
        "nanosecond timestamp before each edit so coarse timestamp granularity cannot hide a render."
    )


def main() -> int:
    arguments = parse_arguments()
    repository = find_repository_root()
    report_path = repository / ".jekyll-cache" / "bench.tsv"
    source_root, ref_name, scratch = choose_source_tree(repository, arguments.ref)
    measurements: dict[str, list[float]] = defaultdict(list)
    profile: list[str] = []
    row_count = 0

    def record(phase: str, run_number: int, seconds: float) -> None:
        nonlocal row_count
        measurements[phase].append(seconds)
        record_tsv_row(
            report_path,
            ref_name,
            phase,
            run_number,
            seconds,
            is_first_row=row_count == 0,
        )
        row_count += 1

    try:
        for source, _output in (
            (POST_SOURCE, POST_OUTPUT),
            (BOOK_SOURCE, BOOK_OUTPUT),
            (SASS_SOURCE, SASS_OUTPUT),
            (LAYOUT_SOURCE, LAYOUT_OUTPUT),
        ):
            if not (source_root / source).is_file():
                raise FileNotFoundError(f"The selected timing input does not exist: {source}")

        if arguments.profile_only:
            _profile_seconds, profile_output = production_build(
                source_root,
                arguments,
                profile=True,
            )
            profile = profile_rows(profile_output)
            save_profile_report(report_path, ref_name, profile)
            print(f"Jekyll --profile table for {ref_name}:")
            print("\n".join(profile))
            print(f"Saved {profile_report_path(report_path, ref_name)}")
            return 0

        for run_number in range(1, arguments.runs + 1):
            prepare_empty_build_state(source_root, report_path)
            cold_seconds, _output = production_build(source_root, arguments)
            record("cold", run_number, cold_seconds)
            print(f"Completed cold run {run_number}: {cold_seconds:.3f} s", flush=True)

            warm_seconds, _warm_output = production_build(source_root, arguments)
            record("warm", run_number, warm_seconds)
            print(f"Completed warm run {run_number}: {warm_seconds:.3f} s", flush=True)
            if run_number == 1:
                _profile_seconds, profile_output = production_build(
                    source_root,
                    arguments,
                    profile=True,
                )
                profile = profile_rows(profile_output)
                save_profile_report(report_path, ref_name, profile)

            serve_measurements(source_root, arguments, run_number, record)

        print_summary(ref_name, measurements, profile)
    finally:
        scratch()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError, TimeoutError) as error:
        print(f"bench: {error}", file=sys.stderr)
        raise SystemExit(1) from error
