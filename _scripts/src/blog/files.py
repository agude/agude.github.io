"""Read and write text files byte for byte, with errors for the command line."""

from __future__ import annotations

import shutil
import tempfile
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


def replace_text(path: Path, text: str) -> None:
    """Write a UTF-8 file in one step, so that a failure leaves the old one whole.

    For a file whose content exists nowhere else.
    """
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", newline="", dir=path.parent, delete=False
        ) as file:
            temporary = Path(file.name)
            file.write(text)
        if path.exists():
            shutil.copymode(path, temporary)
        else:
            temporary.chmod(0o644)
        temporary.replace(path)
    except OSError as error:
        raise BlogError(f"cannot write {path}: {error}") from error
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
