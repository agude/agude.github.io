#!/usr/bin/env python3
"""
Sync blog posts and book reviews to AT Protocol via standard.site lexicons.

Subcommands
  publish          Sync _posts/ and _books/ to PDS document records (and the
                   publication record from _config.yml); write
                   _data/standard_site.json. Requires publication_uri and
                   BSKY_HANDLE/BSKY_APP_PASSWORD. With --dry-run it needs no
                   credentials: it never logs in, reads only public records,
                   refuses every write, and writes no data file.
  validate         Check posts/books parse cleanly (no network, no creds);
                   with --site-dir, cross-check derived paths against the
                   built site in both directions.
  delete-orphans   List (and with --yes, delete) remote records that match
                   no local document. Manual use only — never run in CI.
  init-publication Create the site.standard.publication record (one-time setup).

Run from _scripts/:
  uv run python atproto/publish.py publish \\
      --posts-dir ../_posts --books-dir ../_books \\
      --data-out ../_data/standard_site.json [--dry-run]

  uv run python atproto/publish.py validate --posts-dir ../_posts --books-dir ../_books

  uv run python atproto/publish.py init-publication
"""

import argparse
import html
import json
import os
import re
import sys
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from datetime import time as dt_time
from pathlib import Path
from typing import Any, NamedTuple
from zoneinfo import ZoneInfo

import requests
import yaml

from blog.front_matter import parse_front_matter

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PDS_URL = "https://bsky.social"
HTTP_TIMEOUT = 30  # seconds; a hung PDS must not stall the deploy job
READ_RETRIES = 3  # idempotent reads retry on transient failures; writes don't

# Must match the `timezone:` key in _config.yml: Jekyll's future-post
# cutoff uses the site timezone, and using UTC here would let an evening
# build see "tomorrow's" post as publishable while Jekyll skips it.
SITE_TZ = ZoneInfo("America/Los_Angeles")


def is_future(instant: datetime, site_time: datetime | None = None) -> bool:
    """
    Whether Jekyll leaves a dated document out of the build.

    Jekyll (future: false) does not write a post or collection document
    whose date is after `site.time`, comparing whole seconds. CI fixes
    `site.time` with a `time:` overlay and passes the same instant here
    (--site-time), so the publisher and the build agree even when a run
    crosses midnight. None means now, matching a build without the overlay.
    """
    now = site_time or datetime.now(SITE_TZ)
    return int(instant.timestamp()) > int(now.timestamp())


def document_instant(date_val: Any) -> datetime:
    """
    The instant Jekyll assigns to a front-matter or filename date.

    Matches Jekyll 4.4 (SafeYAML, then Utils.parse_date): a bare date is
    midnight in the site timezone. Unquoted YAML timestamps without an
    offset are UTC; quoted timestamps without an offset use the site
    timezone. Explicit offsets are kept. Unsupported formats raise.
    """
    if isinstance(date_val, datetime):
        return date_val if date_val.tzinfo else date_val.replace(tzinfo=UTC)
    if isinstance(date_val, date):
        return datetime.combine(date_val, dt_time(), SITE_TZ)
    # A bare quoted date parses to midnight, which then takes the site
    # timezone like any other timestamp without an offset.
    text = str(date_val).strip()
    try:
        value = datetime.fromisoformat(text)
    except ValueError as exc:
        raise ValueError(
            f"cannot tell when Jekyll publishes date {text!r}; use YYYY-MM-DD HH:MM:SS -ZZZZ"
        ) from exc
    return value if value.tzinfo else value.replace(tzinfo=SITE_TZ)


def parse_site_time(text: str) -> datetime:
    """Parse --site-time: ISO 8601 with a UTC offset, as Jekyll's `time:` takes."""
    try:
        value = datetime.fromisoformat(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"not an ISO 8601 timestamp: {text!r}") from exc
    if value.tzinfo is None:
        raise argparse.ArgumentTypeError(f"needs a UTC offset: {text!r}")
    return value


class PublishError(Exception):
    """Fatal pipeline error; main() converts it to a message and exit 1."""


_CONFIG_FILE = Path(__file__).parent.parent.parent / "_config.yml"

POST_FILENAME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})-(.+)\.md$")

# Mirrors TextProcessingUtils.markdown_title_text and plain_title_text in the
# Ruby build, so the record title matches the site's meta tags.
_TITLE_BR_RE = re.compile(r"\s*<br\s*/?\s*>\s*", re.IGNORECASE)
_TITLE_TAG_RE = re.compile(r"</?[a-zA-Z][^>]*>")


def _plain_title(title: object) -> str:
    """Return a front matter title as plain text for a standard.site record.

    Bluesky shows the record title as literal text, so an entity such as
    &nbsp; or a <br> would appear on the card. <br> becomes one space, other
    tags are dropped, and entities are decoded.
    """
    text = _TITLE_BR_RE.sub(" ", str(title or ""))
    return html.unescape(_TITLE_TAG_RE.sub("", text))


MANAGED_FIELDS = frozenset({"$type", "site", "path", "title", "description", "tags", "publishedAt"})

# Publication fields the pipeline manages; values come from _config.yml so
# site metadata has a single home (title → name, description, url).
PUBLICATION_MANAGED_FIELDS = frozenset({"$type", "url", "name", "description", "preferences"})


def desired_publication_record(config: dict) -> dict[str, Any]:
    for key in ("title", "description", "url"):
        if not config.get(key):
            raise PublishError(f"_config.yml is missing {key!r}")
    return {
        "$type": "site.standard.publication",
        "url": str(config["url"]).rstrip("/"),
        "name": str(config["title"]),
        "description": str(config["description"]),
        "preferences": {"showInDiscover": True},
    }


# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------


def load_config(config_path: Path = _CONFIG_FILE) -> dict:
    with config_path.open(encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def get_publication_uri(config: dict) -> str:
    return config.get("standard_site", {}).get("publication_uri", "") or ""


def did_from_publication_uri(uri: str) -> str:
    """
    Return the DID authority of an at://did:.../... URI. A handle authority
    is rejected: resolving it would need a lookup, and the committed URI
    always names the DID.
    """
    m = re.match(r"\Aat://(did:[a-z]+:[^/]+)/", uri)
    if not m:
        raise PublishError(f"publication_uri does not name a DID: {uri!r}")
    return m.group(1)


# ---------------------------------------------------------------------------
# Post parsing
# ---------------------------------------------------------------------------


def _slugify(name_slug: str) -> str:
    """
    Approximate Jekyll's default slugify for the permalink :slug token:
    lowercase, runs of non-alphanumerics become a single hyphen, and
    leading/trailing hyphens are stripped (underscores become hyphens).
    Unicode letters/digits are kept via str.isalnum(); the CI cross-check
    (validate --site-dir) verifies every derived path against the real
    build, so any residual divergence from Jekyll fails loudly there.
    """
    out: list[str] = []
    pending_hyphen = False
    for ch in name_slug.lower():
        if ch.isalnum():
            if pending_hyphen and out:
                out.append("-")
            out.append(ch)
            pending_hyphen = False
        else:
            pending_hyphen = True
    return "".join(out)


def parse_post(path: Path, site_time: datetime | None = None) -> dict | None:
    """
    Parse a post file and return managed record fields, or None to skip.

    Skips unpublished files (published: false — real drafts live in
    _drafts/, which is never scanned; a draft: key in _posts/ is NOT
    honored by Jekyll, so honoring it here would desync the record set
    from the built site) and files that don't match YYYY-MM-DD-slug.md. Raises yaml.YAMLError on broken front matter
    and ValueError on slug/permalink overrides (Jekyll would serve the page
    somewhere other than the derived path, so the record would point at a
    404 — callers must fail, not warn). A present-but-unusable 'date' key
    omits publishedAt so callers fail loudly rather than shipping garbage.
    """
    m = POST_FILENAME_RE.match(path.name)
    if not m:
        return None

    date_str, slug = m.group(1), m.group(2)

    fm = parse_front_matter(path.read_text(encoding="utf-8"))

    if fm.get("published") is False:
        return None

    _reject_permalink_overrides(fm)

    record: dict[str, Any] = {
        "$type": "site.standard.document",
        "path": f"/blog/{_slugify(slug)}/",
        "title": _plain_title(fm.get("title")),
    }

    if "date" in fm and fm["date"] is not None:
        if _can_derive_date(fm["date"]):
            record["publishedAt"] = _to_publish_date(fm["date"])
    else:
        record["publishedAt"] = f"{date_str}T00:00:00Z"

    # Jekyll builds with future: false, so a future-dated post has no page
    # yet; publishing a record for it would fail the site cross-check. The
    # reverse sweep picks it up once its date arrives and it is built.
    if "publishedAt" in record and is_future(
        document_instant(fm.get("date") or date_str), site_time
    ):
        return None

    if "description" in fm and fm["description"] is not None:
        record["description"] = str(fm["description"]).strip()

    cats = fm.get("categories")
    if cats:
        tags = [str(c) for c in (cats if isinstance(cats, list) else [cats]) if c]
        if tags:
            record["tags"] = tags

    return record


def _reject_permalink_overrides(fm: dict) -> None:
    if "slug" in fm or "permalink" in fm:
        raise ValueError(
            "explicit slug/permalink front matter is not supported: Jekyll "
            "would serve the page away from the filename-derived path, so "
            "the AT record would point at a 404"
        )


def _can_derive_date(date_val: Any) -> bool:
    """Return True if date_val can produce a valid YYYY-MM-DD publishedAt."""
    # str() of a date or datetime is ISO 8601, so one check covers YAML
    # dates, YAML timestamps, and quoted strings.
    return bool(re.match(r"^\d{4}-\d{2}-\d{2}", str(date_val)))


def _to_publish_date(date_val: Any) -> str:
    # str() zero-pads the year; strftime("%Y") does not on glibc, which
    # would give an invalid RFC 3339 year before 1000.
    return f"{str(date_val)[:10]}T00:00:00Z"


def parse_book(path: Path, books_dir: Path, site_time: datetime | None = None) -> dict | None:
    """
    Parse a book review file and return managed record fields, or None to skip.

    Books live in _books/ with no date-prefixed filename; the collection
    permalink is /books/:path/, which keeps the filename stem verbatim
    (unlike posts' :slug, which slugifies). publishedAt comes from the
    required 'date' front matter; when it can't be derived the key is left
    out so callers can fail loudly. Re-read reviews (canonical_url front
    matter) are skipped: the canonical page owns the record. Raises like
    parse_post (yaml.YAMLError, ValueError on slug/permalink overrides).
    """
    fm = parse_front_matter(path.read_text(encoding="utf-8"))

    if fm.get("published") is False:
        return None

    # Re-read reviews (nested under _books/<book>/) carry canonical_url
    # pointing at the canonical review page; they are built and served but
    # deliberately get no AT record — the canonical page is the document.
    if fm.get("canonical_url"):
        return None

    # Jekyll's /books/:path/ permalink includes subdirectories, so a nested
    # file would be served at /books/<sub>/<stem>/ while this parser derives
    # /books/<stem>/. Site convention says nested files are re-read reviews;
    # one without canonical_url is an anomaly we refuse to guess about.
    if len(path.relative_to(books_dir).parts) > 1:
        raise ValueError(
            "nested book review lacks canonical_url front matter — nested "
            "files are re-read reviews; add canonical_url or move the file "
            "to the top of _books/"
        )

    _reject_permalink_overrides(fm)

    record: dict[str, Any] = {
        "$type": "site.standard.document",
        "path": f"/books/{path.stem}/",
        "title": _plain_title(fm.get("title")),
        "tags": ["book-reviews"],
    }

    if "date" in fm and fm["date"] is not None and _can_derive_date(fm["date"]):
        record["publishedAt"] = _to_publish_date(fm["date"])
        # Jekyll keeps a future-dated review in the collection but writes no
        # page for it, so it gets no record yet; see parse_post.
        if is_future(document_instant(fm["date"]), site_time):
            return None

    return record


# ---------------------------------------------------------------------------
# AT Protocol client
# ---------------------------------------------------------------------------


class AtprotoClient:
    """Thin wrapper around the XRPC calls needed for standard.site syncing."""

    def __init__(
        self,
        pds_url: str,
        handle: str,
        password: str,
        _session: Any = None,
    ) -> None:
        self._init_transport(pds_url, _session)
        self._login(handle, password)

    @classmethod
    def read_only(cls, pds_url: str, did: str, _session: Any = None) -> "AtprotoClient":
        """
        A client that never logs in and refuses every write. getRecord and
        listRecords are public, so a dry run needs only the repo's DID.
        """
        client = cls.__new__(cls)
        client._init_transport(pds_url, _session)
        client.did = did
        client._read_only = True
        return client

    def _init_transport(self, pds_url: str, session: Any) -> None:
        self._pds = pds_url.rstrip("/")
        self._http = session if session is not None else requests.Session()
        # Requests otherwise reads ~/.netrc (or $NETRC) and sends that entry's
        # credentials, replacing the bearer token on writes and adding Basic
        # auth to calls that must carry none.
        self._http.trust_env = False
        self.did: str = ""
        self._jwt: str = ""
        self._read_only = False

    def _login(self, handle: str, password: str) -> None:
        # One attempt only: createSession is not idempotent (each call mints
        # a session) and the PDS rate-limits it, so a failure stops the run.
        resp = self._http.post(
            f"{self._pds}/xrpc/com.atproto.server.createSession",
            json={"identifier": handle, "password": password},
            timeout=HTTP_TIMEOUT,
        )
        _check(resp)
        data = resp.json()
        self.did = data["did"]
        self._jwt = data["accessJwt"]

    @staticmethod
    def _retry_request(send: Callable[[], Any]) -> Any:
        """
        Retry transient failures (connection errors, 5xx) on idempotent
        calls only; writes stay one-shot so a timeout can't double-create.
        """
        for attempt in range(READ_RETRIES):
            last = attempt == READ_RETRIES - 1
            try:
                resp = send()
            except requests.RequestException:
                if last:
                    raise
            else:
                if resp.status_code < 500 or last:
                    return resp
            time.sleep(2**attempt)
        raise AssertionError("unreachable")

    def _auth(self) -> dict:
        if self._read_only:
            return {}
        return {"Authorization": f"Bearer {self._jwt}"}

    def _refuse_write(self, method: str) -> None:
        # Backstop for dry runs: a missed dry_run check in sync_documents
        # must fail here, before any request reaches the PDS.
        if self._read_only:
            raise PublishError(f"read-only client: refusing {method}")

    def list_records(self, collection: str) -> list[dict]:
        """Fetch all records in a collection, following cursor pagination."""
        records: list[dict] = []
        cursor: str | None = None
        while True:
            params: dict[str, Any] = {
                "repo": self.did,
                "collection": collection,
                "limit": 100,
            }
            if cursor:
                params["cursor"] = cursor
            resp = self._retry_request(
                # Bind params per iteration; the loop rebinds it each page.
                lambda params=params: self._http.get(
                    f"{self._pds}/xrpc/com.atproto.repo.listRecords",
                    params=params,
                    headers=self._auth(),
                    timeout=HTTP_TIMEOUT,
                )
            )
            _check(resp)
            data = resp.json()
            records.extend(data.get("records", []))
            cursor = data.get("cursor")
            if not cursor:
                break
        return records

    def create_record(self, collection: str, record: dict) -> str:
        """Create a record and return its AT-URI."""
        self._refuse_write("create_record")
        resp = self._http.post(
            f"{self._pds}/xrpc/com.atproto.repo.createRecord",
            json={"repo": self.did, "collection": collection, "record": record},
            headers=self._auth(),
            timeout=HTTP_TIMEOUT,
        )
        _check(resp)
        return resp.json()["uri"]

    def get_record(self, repo: str, collection: str, rkey: str) -> dict | None:
        """Fetch one record ({uri, cid, value}), or None if it doesn't exist."""
        resp = self._retry_request(
            lambda: self._http.get(
                f"{self._pds}/xrpc/com.atproto.repo.getRecord",
                params={"repo": repo, "collection": collection, "rkey": rkey},
                timeout=HTTP_TIMEOUT,
            )
        )
        if resp.status_code == 400 and "RecordNotFound" in resp.text:
            return None
        _check(resp)
        return resp.json()

    def delete_record(self, collection: str, rkey: str) -> None:
        """Delete a record. Only used by the manual delete-orphans command."""
        self._refuse_write("delete_record")
        resp = self._http.post(
            f"{self._pds}/xrpc/com.atproto.repo.deleteRecord",
            json={"repo": self.did, "collection": collection, "rkey": rkey},
            headers=self._auth(),
            timeout=HTTP_TIMEOUT,
        )
        _check(resp)

    def put_record(
        self, collection: str, rkey: str, record: dict, swap_cid: str | None = None
    ) -> None:
        """
        Overwrite an existing record. swap_cid makes the read-modify-write
        atomic: the PDS rejects the write if the record changed since it
        was read (another standard.site client may edit concurrently).
        """
        self._refuse_write("put_record")
        body: dict[str, Any] = {
            "repo": self.did,
            "collection": collection,
            "rkey": rkey,
            "record": record,
        }
        if swap_cid is not None:
            body["swapRecord"] = swap_cid
        resp = self._http.post(
            f"{self._pds}/xrpc/com.atproto.repo.putRecord",
            json=body,
            headers=self._auth(),
            timeout=HTTP_TIMEOUT,
        )
        _check(resp)


def _check(resp: Any) -> None:
    if not resp.ok:
        raise PublishError(f"PDS error {resp.status_code}: {resp.text}")


# ---------------------------------------------------------------------------
# Sync logic
# ---------------------------------------------------------------------------


def _extract_rkey(uri: str) -> str:
    # The rkey addresses writes and deletes, so a URI that is not
    # at://<authority>/<collection>/<rkey> stops the run instead of
    # yielding some other segment.
    m = re.fullmatch(r"at://[^/]+/[^/]+/([^/]+)/?", uri)
    if not m:
        raise PublishError(f"not an AT-URI with a record key: {uri!r}")
    return m.group(1)


def _verify_publication(client: AtprotoClient, publication_uri: str) -> dict:
    """
    The publication URI partitions every remote query; a well-formed but
    wrong value would hide all existing records and cause a full duplicate
    backfill. Verify it belongs to the authenticated account and exists on
    the PDS before any sync runs. Returns the remote {uri, cid, value}.
    """
    m = re.match(r"\Aat://([^/]+)/site\.standard\.publication/([^/]+)\Z", publication_uri)
    if not m:
        raise PublishError(f"publication_uri is malformed: {publication_uri!r}")
    uri_did, rkey = m.group(1), m.group(2)
    if uri_did != client.did:
        raise PublishError(
            f"publication_uri belongs to {uri_did} but the session is authenticated as {client.did}"
        )
    remote = client.get_record(client.did, "site.standard.publication", rkey)
    if remote is None:
        raise PublishError(f"publication record does not exist on the PDS: {publication_uri}")
    return remote


def _managed_subset(record: dict) -> dict:
    return {k: v for k, v in record.items() if k in MANAGED_FIELDS}


def _records_differ(local: dict, remote: dict) -> bool:
    return _managed_subset(local) != _managed_subset(remote)


def _document_sources(
    posts_dir: Path, books_dir: Path | None, site_time: datetime | None
) -> list[tuple[Path, Callable[[Path], dict | None]]]:
    sources: list[tuple[Path, Callable[[Path], dict | None]]] = [
        (posts_dir, lambda f: parse_post(f, site_time))
    ]
    if books_dir is not None:
        bd = books_dir
        sources.append((bd, lambda f: parse_book(f, bd, site_time)))
    return sources


def _source_files(src_dir: Path) -> list[Path]:
    """
    All candidate markdown files under src_dir, recursively, mirroring
    Jekyll: directories starting with '_' (templates) are not read.
    """

    def included(f: Path) -> bool:
        rel = f.relative_to(src_dir)
        if any(part.startswith("_") for part in rel.parts[:-1]):
            return False
        # Jekyll's EntryFilter also skips special and backup files. Backups
        # ending in "~" never match the *.md glob, so only prefixes remain.
        return not rel.name.startswith(("_", ".", "#"))

    return sorted(f for f in src_dir.rglob("*.md") if included(f))


def _require_dir(path: Path | None, label: str) -> bool:
    """True if path is None or an existing directory; error otherwise."""
    if path is None or path.is_dir():
        return True
    print(f"ERROR: {label} does not exist: {path}", file=sys.stderr)
    return False


def _collect_documents(posts_dir: Path, books_dir: Path | None, site_time: datetime | None = None):
    """
    Yield (doc_file, record_or_None, errors) for every candidate file.

    Single source of truth for the per-document rules shared by publish
    and validate: parse failures, empty titles, underivable publishedAt,
    and duplicate paths all surface here. record is None when the file is
    skipped (draft, re-review, non-post filename) or failed to parse.
    """
    site_time = site_time or datetime.now(SITE_TZ)
    seen_paths: dict[str, Path] = {}
    for src_dir, parser in _document_sources(posts_dir, books_dir, site_time):
        for doc_file in _source_files(src_dir):
            try:
                rec = parser(doc_file)
            except yaml.YAMLError as exc:
                yield doc_file, None, [f"invalid YAML front matter: {exc}"]
                continue
            except ValueError as exc:
                yield doc_file, None, [str(exc)]
                continue
            if rec is None:
                continue

            errors: list[str] = []
            if not rec["title"].strip():
                errors.append("missing or empty 'title'")
            if not rec.get("publishedAt"):
                errors.append("cannot derive publishedAt from the 'date' front matter or filename")
            if rec["path"] in seen_paths:
                errors.append(
                    f"duplicate path {rec['path']!r} "
                    f"(also claimed by {seen_paths[rec['path']].name})"
                )
            else:
                seen_paths[rec["path"]] = doc_file
            yield doc_file, rec, errors


class SyncDecisions(NamedTuple):
    """
    Everything one sync will do, decided before its first write. Preview
    prints it and apply carries it out, so the two cannot disagree.
    """

    # The new publication record and the cid it replaces, or None if current.
    publication: tuple[dict, str] | None
    # (path, record, (rkey, cid) it replaces) in write order. None creates.
    documents: list[tuple[str, dict, tuple[str, str] | None]]
    # path → AT-URI of each local document that already has a remote record.
    links: dict[str, str]
    # Paths of remote records that match no local document.
    orphans: list[str]


def _decide_sync(
    local: dict[str, dict],
    remote_publication: dict,
    remote_documents: list[dict],
    publication_uri: str,
    config: dict,
    did: str,
) -> SyncDecisions:
    """
    Compare the local documents and config with the remote records.

    Raises if any part of the remote state cannot be synced safely. Every
    overwrite is a compare-and-swap, and cid is optional in the lexicon, so
    a record that needs one but came without it stops the sync here.
    """
    # --- Keep the publication record itself in sync with _config.yml ---
    publication = None
    desired_pub = desired_publication_record(config)
    remote_pub = remote_publication["value"]
    if {k: v for k, v in remote_pub.items() if k in PUBLICATION_MANAGED_FIELDS} != desired_pub:
        pub_cid = remote_publication.get("cid")
        if not pub_cid:
            raise PublishError(
                "getRecord returned no cid for the publication record; "
                "refusing a non-atomic overwrite"
            )
        publication = ({**remote_pub, **desired_pub}, pub_cid)

    # Only records belonging to our publication are managed; documents other
    # apps (Leaflet, pckt, ...) may create in this collection are ignored.
    remote: dict[str, tuple[str, str | None, dict]] = {}  # path → (rkey, cid, value)
    for item in remote_documents:
        value: dict = item["value"]
        if value.get("site") != publication_uri:
            continue
        path_key: str = value.get("path", "")
        rkey = _extract_rkey(item["uri"])
        if path_key in remote:
            raise PublishError(
                f"duplicate remote path {path_key!r}: rkeys {remote[path_key][0]} and {rkey}"
            )
        remote[path_key] = (rkey, item.get("cid"), value)

    documents: list[tuple[str, dict, tuple[str, str] | None]] = []
    links: dict[str, str] = {}
    for path_key, local_rec in local.items():
        if path_key not in remote:
            documents.append((path_key, local_rec, None))
            continue
        rkey, cid, remote_rec = remote[path_key]
        links[path_key] = f"at://{did}/site.standard.document/{rkey}"
        if not _records_differ(local_rec, remote_rec):
            continue
        if not cid:
            raise PublishError(
                f"listRecords returned no cid for {path_key!r}; refusing a non-atomic overwrite"
            )
        unmanaged = {k: v for k, v in remote_rec.items() if k not in MANAGED_FIELDS}
        documents.append((path_key, {**unmanaged, **local_rec}, (rkey, cid)))

    orphans = [path_key for path_key in remote if path_key not in local]
    return SyncDecisions(publication, documents, links, orphans)


def _print_preview(decisions: SyncDecisions) -> None:
    if decisions.publication is not None:
        print("[dry-run] Would update publication record")
    for path_key, _record, replaces in decisions.documents:
        print(f"[dry-run] Would {'update' if replaces else 'create'}: {path_key}")


def _apply_sync(
    client: AtprotoClient, publication_uri: str, decisions: SyncDecisions
) -> dict[str, str]:
    """
    Write every decided change and return path → AT-URI for every local
    document. The first failure stops the run and leaves the earlier writes
    in place; a rerun reads the remote records again and continues from them.
    """
    if decisions.publication is not None:
        record, cid = decisions.publication
        try:
            client.put_record(
                "site.standard.publication", _extract_rkey(publication_uri), record, swap_cid=cid
            )
        except PublishError as exc:
            hint = (
                " It changed on the PDS after it was read; rerun to retry."
                if "InvalidSwap" in str(exc)
                else ""
            )
            raise PublishError(f"Updating the publication record failed.{hint} {exc}") from exc
        print("Updated publication record from _config.yml")

    links = dict(decisions.links)
    for path_key, record, replaces in decisions.documents:
        if replaces is None:
            links[path_key] = client.create_record("site.standard.document", record)
            print(f"Created: {path_key} → {links[path_key]}")
        else:
            rkey, cid = replaces
            stamped = {**record, "updatedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
            client.put_record("site.standard.document", rkey, stamped, swap_cid=cid)
            print(f"Updated: {path_key}")
    return links


def sync_documents(
    client: AtprotoClient,
    posts_dir: Path,
    data_out: Path,
    publication_uri: str,
    config: dict,
    books_dir: Path | None = None,
    dry_run: bool = False,
    site_time: datetime | None = None,
) -> None:
    """
    Sync local posts (and books) to PDS document records; write data file.

    Every local and remote check finishes before the first write.
    """

    if not publication_uri:
        # site is a required document field, and an empty value here would
        # also make the merge strip site from existing remote records.
        raise PublishError("sync_documents requires a publication_uri")

    if not (_require_dir(posts_dir, "posts dir") and _require_dir(books_dir, "books dir")):
        raise PublishError("missing input directory")

    remote_publication = _verify_publication(client, publication_uri)

    # --- Collect local documents ---
    # Shares _collect_documents with validate so the CI gate and the
    # publisher cannot drift; any per-document error aborts the sync.
    local: dict[str, dict] = {}
    for doc_file, rec, errors in _collect_documents(posts_dir, books_dir, site_time):
        if errors:
            raise PublishError("; ".join(f"{doc_file.name}: {msg}" for msg in errors))
        if rec is None:
            raise AssertionError("collector yielded no record and no errors")
        rec["site"] = publication_uri
        local[rec["path"]] = rec

    if not local:
        # The same guard as delete_orphans: an existing-but-wrong input
        # directory would otherwise mark every remote record as an orphan
        # and write an empty data file, dropping every document link tag.
        raise PublishError(
            "no local documents found — refusing to sync and write an empty "
            "data file (check --posts-dir/--books-dir)"
        )

    decisions = _decide_sync(
        local,
        remote_publication,
        client.list_records("site.standard.document"),
        publication_uri,
        config,
        client.did,
    )

    if dry_run:
        _print_preview(decisions)
        # A preview has no URI for a record it would create, and a partial
        # map would change the next local build, so it only counts the links.
        print(f"[dry-run] Would write {len(local)} entries to {data_out}")
    else:
        links = _apply_sync(client, publication_uri, decisions)
        data_out.parent.mkdir(parents=True, exist_ok=True)
        data_out.write_text(json.dumps(links, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    for path_key in decisions.orphans:
        msg = f"orphan remote record (no matching local post): {path_key}"
        print(f"WARNING: {msg}", file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS"):
            # Surface on the run summary page; plain stderr WARNINGs in
            # a green run are invisible in practice.
            print(f"::warning title=AT Protocol orphan record::{msg}")

    updated = sum(replaces is not None for _, _, replaces in decisions.documents)
    created = len(decisions.documents) - updated
    unchanged = len(local) - len(decisions.documents)
    print(
        f"created={created} updated={updated} unchanged={unchanged} "
        f"orphaned={len(decisions.orphans)}"
    )


# ---------------------------------------------------------------------------
# validate
# ---------------------------------------------------------------------------


# Sections of _site the reverse sweep covers. The keys are load-bearing:
# removing one stops sweeping that section entirely. Each value matches the
# depth-1 pages that are deliberately not documents — blog pagination and
# the enumerated books listing pages (enumerated, not patterned, so a real
# review named like a listing page cannot be silently exempted). Redirect
# stubs (renamed slugs) are detected by content, not name.
SWEPT_SECTIONS = {
    "blog": re.compile(r"^page\d+$"),
    "books": re.compile(r"^(authors|by-author|by-award|by-rating|by-series|by-title|covers)$"),
}


def _reverse_sweep_errors(site_dir: Path, record_paths: set[str]) -> list[str]:
    """
    The other direction of the site cross-check: every depth-1 built page
    under /blog/ and /books/ must have an AT record, unless it is a known
    listing/pagination page or a redirect stub. Catches documents that the
    source globs silently miss (the failure mode of an accidental skip).
    """
    errors: list[str] = []
    for section, skip_re in SWEPT_SECTIONS.items():
        if not (site_dir / section).is_dir():
            errors.append(
                f"expected section /{section}/ missing from built site — "
                "the reverse sweep would be vacuous"
            )
            continue
        for index_file in sorted((site_dir / section).glob("*/index.html")):
            name = index_file.parent.name
            if skip_re.match(name):
                continue
            # A redirect stub's refresh tag sits in the first few hundred
            # characters; reading only that prefix keeps large pages cheap.
            with index_file.open(encoding="utf-8", errors="replace") as handle:
                head = handle.read(600)
            if 'http-equiv="refresh"' in head:
                continue
            path_str = f"/{section}/{name}/"
            if path_str not in record_paths:
                errors.append(
                    f"built page {path_str} has no AT record — if intentional, "
                    "add it to SWEPT_SECTIONS; otherwise a source file is "
                    "being missed"
                )
    return errors


def validate_documents(
    posts_dir: Path,
    books_dir: Path | None = None,
    site_dir: Path | None = None,
    expected_publication_uri: str = "",
    site_time: datetime | None = None,
) -> bool:
    """
    Validate all posts (and books) for AT Protocol compatibility.

    Requires no credentials, config, or network access. Runs the same
    _collect_documents pipeline as publish so the CI gate cannot drift
    from the gated behavior. With site_dir, additionally cross-checks in
    both directions: every derived record path must exist in the built
    site, and every built document page must map to a record.

    Returns True if all publishable documents are valid.
    """
    if not (
        _require_dir(posts_dir, "posts dir")
        and _require_dir(books_dir, "books dir")
        and _require_dir(site_dir, "site dir")
    ):
        return False

    error_count = 0
    record_paths: set[str] = set()

    for doc_file, rec, errors in _collect_documents(posts_dir, books_dir, site_time):
        for msg in errors:
            print(f"ERROR: {doc_file.name}: {msg}", file=sys.stderr)
            error_count += 1
        if rec is None:
            continue
        record_paths.add(rec["path"])

        if site_dir is not None:
            built = site_dir / rec["path"].strip("/") / "index.html"
            if not built.is_file():
                print(
                    f"ERROR: {doc_file.name}: derived path {rec['path']!r} "
                    f"not found in built site ({built})",
                    file=sys.stderr,
                )
                error_count += 1

    if site_dir is not None:
        for msg in _reverse_sweep_errors(site_dir, record_paths):
            print(f"ERROR: {msg}", file=sys.stderr)
            error_count += 1

        # The built site must carry the verification file with the exact
        # configured URI (no trailing newline — verifiers compare exactly).
        if expected_publication_uri:
            wk = site_dir / ".well-known" / "site.standard.publication"
            if not wk.is_file():
                print(
                    f"ERROR: built site is missing {wk}",
                    file=sys.stderr,
                )
                error_count += 1
            elif wk.read_text(encoding="utf-8") != expected_publication_uri:
                print(
                    f"ERROR: {wk} content does not match standard_site.publication_uri",
                    file=sys.stderr,
                )
                error_count += 1

    return error_count == 0


def delete_orphans(
    client: AtprotoClient,
    posts_dir: Path,
    books_dir: Path,
    publication_uri: str,
    confirmed: bool = False,
) -> None:
    """
    Manual cleanup for remote records that match no local document (e.g.
    after a bad publish or a deleted post). Lists orphans; deletes them
    only when confirmed. Never run in CI — deletion is a human decision.
    """
    if not publication_uri:
        raise PublishError("delete-orphans requires a publication_uri")
    if not (_require_dir(posts_dir, "posts dir") and _require_dir(books_dir, "books dir")):
        raise PublishError("missing input directory")

    _verify_publication(client, publication_uri)

    local_paths: set[str] = set()
    for doc_file, rec, errors in _collect_documents(posts_dir, books_dir):
        if errors:
            raise PublishError("; ".join(f"{doc_file.name}: {msg}" for msg in errors))
        if rec is None:
            raise AssertionError("collector yielded no record and no errors")
        local_paths.add(rec["path"])

    if not local_paths:
        # An existing-but-wrong --posts-dir would classify every remote
        # record as an orphan; never treat an empty local corpus as license
        # to delete everything.
        raise PublishError(
            "no local documents found — refusing to treat every remote "
            "record as an orphan (check --posts-dir/--books-dir)"
        )

    orphans: list[tuple[str, str]] = []  # (path, rkey)
    for item in client.list_records("site.standard.document"):
        value = item["value"]
        if value.get("site") != publication_uri:
            continue
        if value.get("path", "") not in local_paths:
            orphans.append((value.get("path", "<no path>"), _extract_rkey(item["uri"])))

    if not orphans:
        print("No orphan records found.")
        return

    for path_str, rkey in orphans:
        if confirmed:
            client.delete_record("site.standard.document", rkey)
            print(f"Deleted orphan: {path_str} (rkey {rkey})")
        else:
            print(f"Orphan: {path_str} (rkey {rkey})")

    if not confirmed:
        print(f"{len(orphans)} orphan(s) found. Re-run with --yes to delete.")


# ---------------------------------------------------------------------------
# init-publication subcommand
# ---------------------------------------------------------------------------


def init_publication(client: AtprotoClient, config: dict) -> None:
    existing = get_publication_uri(config)
    if existing:
        raise PublishError(f"publication_uri is already set in _config.yml: {existing!r}")
    # The config guard is local-only; also check the PDS so running twice
    # before committing cannot create two publication records.
    remote_pubs = client.list_records("site.standard.publication")
    if remote_pubs:
        uris = ", ".join(item["uri"] for item in remote_pubs)
        raise PublishError(
            f"publication record(s) already exist on the PDS: {uris} — "
            "put the URI in _config.yml instead of creating another"
        )
    at_uri = client.create_record("site.standard.publication", desired_publication_record(config))
    print(f"Publication record created: {at_uri}")
    print("Add this URI to _config.yml → standard_site.publication_uri and commit.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _get_env(name: str) -> str:
    val = os.environ.get(name, "")
    if not val:
        raise PublishError(f"environment variable {name!r} is not set")
    return val


def main(argv: list[str] | None = None) -> None:
    try:
        _dispatch(argv)
    except PublishError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


# CLI help text. Each help= and description= argument in _dispatch sits on
# its own line, which mutmut skips (do_not_mutate_patterns in
# pyproject.toml): help wording is not a contract. Text longer than one line
# lives here, outside any function, where mutmut does not mutate.
_SITE_TIME_HELP = (
    "Jekyll's site.time for the build being checked (ISO 8601 with "
    "offset); documents dated after it are skipped. Default: now"
)
_DRY_RUN_HELP = (
    "Print the plan without credentials: never log in, read only public "
    "records, refuse every write, and write no data file"
)


def _dispatch(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # publish and validate must apply the same cutoff as the build they
    # check, so both take Jekyll's site.time from one definition.
    site_time_p = argparse.ArgumentParser(add_help=False)
    site_time_p.add_argument(
        "--site-time",
        type=parse_site_time,
        default=None,
        help=_SITE_TIME_HELP,
    )

    pub_p = sub.add_parser(
        "publish",
        parents=[site_time_p],
        help="Sync posts and books to PDS document records",
    )
    pub_p.add_argument("--posts-dir", required=True, type=Path)
    pub_p.add_argument("--books-dir", required=True, type=Path)
    pub_p.add_argument("--data-out", required=True, type=Path)
    pub_p.add_argument(
        "--dry-run",
        action="store_true",
        help=_DRY_RUN_HELP,
    )

    sub.add_parser(
        "init-publication",
        help="Create publication record (one-time)",
    )

    val_p = sub.add_parser(
        "validate",
        parents=[site_time_p],
        help="Validate posts and books for AT Protocol compatibility (no network, no credentials)",
    )
    val_p.add_argument("--posts-dir", required=True, type=Path)
    val_p.add_argument("--books-dir", required=True, type=Path)
    val_p.add_argument("--site-dir", type=Path, default=None)

    del_p = sub.add_parser(
        "delete-orphans",
        help="List/delete remote records with no local document (manual only)",
    )
    del_p.add_argument("--posts-dir", required=True, type=Path)
    del_p.add_argument("--books-dir", required=True, type=Path)
    del_p.add_argument(
        "--yes",
        action="store_true",
        help="Actually delete",
    )

    args = parser.parse_args(argv)

    # validate needs no credentials or network; it reads only local files
    # (including _config.yml for the expected publication URI).
    if args.cmd == "validate":
        ok = validate_documents(
            args.posts_dir,
            books_dir=args.books_dir,
            site_dir=args.site_dir,
            expected_publication_uri=get_publication_uri(load_config()),
            site_time=args.site_time,
        )
        if not ok:
            sys.exit(1)
        return

    config = load_config()
    publication_uri = get_publication_uri(config)

    # The pre-Phase-3 "skip when unconfigured" grace path is gone: the URI
    # is committed, so an empty value now means a broken config and must
    # fail the build, not silently un-publish everything (repo rule 5).
    if args.cmd == "publish" and not publication_uri:
        raise PublishError(
            "standard_site.publication_uri is not set in _config.yml — "
            "refusing to publish with a blank partition key"
        )

    # A dry run only reads public records, so it never logs in, even when
    # BSKY_* is set: its behavior must not depend on the caller's shell.
    if args.cmd == "publish" and args.dry_run:
        client = AtprotoClient.read_only(PDS_URL, did_from_publication_uri(publication_uri))
    else:
        handle = _get_env("BSKY_HANDLE")
        password = _get_env("BSKY_APP_PASSWORD")
        client = AtprotoClient(PDS_URL, handle, password)

    if args.cmd == "publish":
        sync_documents(
            client,
            args.posts_dir,
            args.data_out,
            publication_uri,
            config,
            books_dir=args.books_dir,
            dry_run=args.dry_run,
            site_time=args.site_time,
        )
    elif args.cmd == "delete-orphans":
        delete_orphans(
            client,
            args.posts_dir,
            args.books_dir,
            publication_uri,
            confirmed=args.yes,
        )
    elif args.cmd == "init-publication":
        init_publication(client, config)


if __name__ == "__main__":
    main()
