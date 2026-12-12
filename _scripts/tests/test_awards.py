"""Tests for blog.books._awards."""

import pytest
from wikidata_fake import FakeWikidata, item_claims

from blog.books._awards import AWARD_FAMILIES, read_awards

HUGO, NEBULA, LOCUS = "Q188914", "Q194285", "Q754655"


def award(*, part_of: str | None = None, subclass_of: str | None = None) -> dict:
    claims = item_claims("P361", part_of) if part_of else {}
    return {"claims": claims | (item_claims("P279", subclass_of) if subclass_of else {})}


def awards_of(graph: dict, *won: str) -> list[str]:
    return read_awards({"claims": item_claims("P166", *won)}, FakeWikidata(graph))


def chain(length: int, link: str) -> dict:
    """Return awards Q1 to Q<length>, each linked to the next, and the last to Hugo."""
    parents = [f"Q{number}" for number in range(2, length + 1)] + [HUGO]
    return {f"Q{number}": award(**{link: parent}) for number, parent in enumerate(parents, 1)}


def test_the_families_have_distinct_names():
    assert len(set(AWARD_FAMILIES.values())) == len(AWARD_FAMILIES)


def test_a_work_without_awards():
    assert read_awards({"claims": {}}, FakeWikidata({})) == []


def test_awards_are_sorted_and_listed_once():
    graph = {"Q1": award(part_of=HUGO), "Q2": award(subclass_of=HUGO)}
    assert awards_of(graph, NEBULA, "Q1", "Q2", HUGO) == ["hugo", "nebula"]


def test_an_award_of_no_known_family_is_left_out():
    assert awards_of({"Q1": award()}, "Q1", LOCUS) == ["locus"]


@pytest.mark.parametrize("link", ["part_of", "subclass_of"])
def test_the_search_goes_five_levels_up(link):
    assert awards_of(chain(5, link), "Q1") == ["hugo"]
    assert awards_of(chain(6, link), "Q1") == []


def test_a_cycle_ends():
    assert awards_of({"Q1": award(part_of="Q2"), "Q2": award(part_of="Q1")}, "Q1") == []


def test_the_nearest_family_wins():
    graph = {
        "Q1": award(part_of="Q2", subclass_of="Q4"),
        "Q2": award(part_of="Q3"),
        "Q3": award(part_of=LOCUS),
        "Q4": award(subclass_of=NEBULA),
    }
    assert awards_of(graph, "Q1") == ["nebula"]


def test_part_of_wins_over_subclass_of_at_the_same_level():
    assert awards_of({"Q1": award(part_of=HUGO, subclass_of=NEBULA)}, "Q1") == ["hugo"]


def test_a_dead_end_does_not_hide_another_branch():
    graph = chain(5, "part_of") | {"Q5": award(), "Q9": award(part_of="Q1", subclass_of=NEBULA)}
    assert awards_of(graph, "Q9") == ["nebula"]
