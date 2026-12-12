"""Read and write text files byte for byte, with errors for the command line."""

from __future__ import annotations

from pathlib import Path

from blog.errors import BlogError


def read_text(path: Path) -> str:
    """Return a UTF-8 file's text, with its line endings as they are."""
    try:
        with path.open(encoding="utf-8", newline="") as file:
            return file.read()
    except (OSError, UnicodeDecodeError) as error:
        raise BlogError(f"cannot read {path}: {error}") from error


def write_text(path: Path, text: str, *, new: bool = False) -> None:
    """Write a UTF-8 file, with the line endings in `text`. With `new`, never overwrite one."""
    try:
        with path.open("x" if new else "w", encoding="utf-8", newline="") as file:
            file.write(text)
    except OSError as error:
        raise BlogError(f"cannot write {path}: {error}") from error


def create_files(files: dict[Path, str]) -> None:
    """Write new files in order, and say so. Never overwrites one.

    Raises BlogError if one cannot be written. The ones before it stay, and the
    error names them.
    """
    created = []
    for path, text in files.items():
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            write_text(path, text, new=True)
        except (BlogError, OSError) as error:
            kept = f"; already created: {', '.join(created)}" if created else ""
            raise BlogError(f"{error}{kept}") from error
        created.append(str(path))
        print(f"Created {path}")
