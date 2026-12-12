"""A fake Wikidata that serves a fixed graph and counts requests."""

import json
from collections import Counter

import requests

from blog.books.lookup import LOOKUP_LIMIT


def item_claims(prop: str, *qids: str) -> dict:
    return {prop: [{"mainsnak": {"datavalue": {"value": {"id": qid}}}} for qid in qids]}


def string_claim(prop: str, value: str) -> dict:
    return {prop: [{"mainsnak": {"datavalue": {"value": value}}}]}


# A work with no ISBN of its own (so the ISBN comes from its editions) and
# three awards: two share a parent that resolves to Hugo, and one resolves
# to no known family. Q2 is its author.
BOOK_GRAPH = {
    "Q1": {
        "id": "Q1",
        "labels": {"en": {"value": "Fixture Novel"}},
        "sitelinks": {"enwiki": {"title": "Fixture Novel"}},
        "claims": {
            **item_claims("P747", "Q10", "Q11"),
            **item_claims("P166", "Q20", "Q21", "Q22"),
            "P577": [{"mainsnak": {"datavalue": {"value": {"time": "+1989-05-26T00:00:00Z"}}}}],
        },
    },
    "Q2": {
        "labels": {"en": {"value": "Ann Other"}},
        "sitelinks": {"enwiki": {"title": "Ann Other"}},
        "claims": {
            "P742": [
                {"mainsnak": {"datavalue": {"value": name}}}
                for name in ("A. Writer", "Ann: O.", "A&O")
            ],
            **string_claim("P648", "OL1A"),
        },
    },
    "Q10": {
        "labels": {"en": {"value": "French edition"}},
        "claims": {**string_claim("P212", "978-2-000-00000-0"), **item_claims("P407", "Q150")},
    },
    "Q11": {
        "labels": {"en": {"value": "English edition"}},
        "claims": {**string_claim("P212", "978-0-000-00000-0"), **item_claims("P407", "Q1860")},
    },
    "Q20": {"labels": {"en": {"value": "Fixture Award A"}}, "claims": item_claims("P279", "Q30")},
    "Q21": {"labels": {"en": {"value": "Fixture Award B"}}, "claims": item_claims("P279", "Q30")},
    "Q30": {
        "labels": {"en": {"value": "Fixture Award Class"}},
        "claims": item_claims("P361", "Q188914"),
    },
    "Q22": {"labels": {"en": {"value": "Unknown Award"}}, "claims": {}},
}


class FakeWikidata:
    """A Lookup that serves a fixed graph and counts how often each entity is asked for."""

    def __init__(self, graph: dict[str, dict]):
        self.graph = graph
        self.fetched: Counter = Counter()

    def __call__(self, qids) -> dict[str, dict]:
        assert len(qids) <= LOOKUP_LIMIT
        self.fetched.update(qids)
        # Reversed, because Wikidata does not promise to keep the order.
        return {qid: self.graph[qid] for qid in reversed(qids) if qid in self.graph}


def serve(monkeypatch, graph: dict[str, dict], search: list[dict] = ()) -> Counter:
    """Answer every HTTP request from a graph and a list of search results.

    Returns the count of requests for each entity.
    """
    lookup = FakeWikidata(graph)

    def get(_session, _url, *, params, timeout):
        response = requests.Response()
        response.status_code = 200
        if params["action"] == "wbsearchentities":
            data = {"search": list(search)}
        else:
            qids = params["ids"].split("|")
            missing = {qid: {"id": qid, "missing": ""} for qid in qids}
            data = {"entities": missing | lookup(qids)}
        response._content = json.dumps(data).encode()
        return response

    monkeypatch.setattr(requests.Session, "get", get)
    return lookup.fetched
