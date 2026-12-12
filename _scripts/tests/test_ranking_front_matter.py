"""Every ranking script stops on front matter it cannot read, before writing."""

from pathlib import Path

import extract_book_data
import push_ratings_from_ranking
import pytest
import reorder_ranking
from ranking_tree import build_tree

SCRIPTS = [extract_book_data, push_ratings_from_ranking, reorder_ranking]


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda script: script.__name__)
@pytest.mark.parametrize("broken", ["_books/dune.md", "books/by_rating.md"])
@pytest.mark.parametrize("content", ["---\ntitle: Never closed\n", "---\n[bad\n---\n"])
def test_stops_before_writing_and_names_the_file(
    tmp_path: Path, monkeypatch, script, broken: str, content: str
) -> None:
    ranked = "  # 5 Stars\n  - Dune\n  # 4 Stars\n  - Emma\n"
    # The ratings differ from the ranking, so a run that went on would write.
    build_tree(tmp_path, ranked, {"dune": ("Dune", 4), "emma": ("Emma", 5)})
    (tmp_path / broken).write_text(content)
    names = {
        "BOOKS_DIR": tmp_path / "_books",
        "BY_RATING": tmp_path / "books/by_rating.md",
        "BY_RATING_FILE": tmp_path / "books/by_rating.md",
        "OUTPUT_FILE": tmp_path / "state.json",
    }
    for name, path in names.items():
        if hasattr(script, name):
            monkeypatch.setattr(script, name, path)
    monkeypatch.setattr("sys.argv", [script.__name__])
    before = {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    with pytest.raises(SystemExit) as exit_info:
        script.main()

    assert Path(broken).name in str(exit_info.value.code)
    assert {path: path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()} == before
