# AT Protocol / standard.site Integration

This operator's reference describes how alexgude.com publishes to the AT
Protocol (Bluesky's network) using the [standard.site](https://standard.site)
lexicons. It explains how the pieces connect and what to do when they change.

## Identity

- `alexgude.com` **is** the owner's Bluesky handle. The DNS TXT record
  `_atproto.alexgude.com` (managed in Cloudflare) maps the domain to
  the DID `did:plc:y5qiqqtzjmlwggzuttldivxq`. Verify anytime:
  `dig +short TXT _atproto.alexgude.com`.
- All AT records live in that account's PDS (`bsky.social` entryway).
  The publication record's AT-URI is committed in `_config.yml` under
  `standard_site.publication_uri` — it is the partition key for every
  sync and **must never be blank** (blank fails the build by design).

## The pieces

| Piece | Where | Role |
| --- | --- | --- |
| Rules and PDS client | `_scripts/src/blog/atproto/publish.py` | Derives a `site.standard.document` record from each file in `_posts/` and `_books/`, decides what a sync changes, and talks to the PDS. The PDS is the state store: no document AT-URIs are in the repo |
| Public commands | `_cli.py` beside it | `just check-publish` (`just blog publish validate`) checks local files only. `just preview-publish` (`just blog publish preview`) also reads public records. Neither can log in or write |
| Privileged commands | `_admin.py` beside it | `publish`, which only the deploy workflow runs, and `delete-orphans` and `init-publication` for manual recovery. No recipe runs them |
| Well-known generator | `_plugins/src/seo/standard_site_well_known_generator.rb` | Emits `_site/.well-known/site.standard.publication` (bare AT-URI, no trailing newline) |
| Link tags | `_includes/head.html` | `rel="site.standard.publication"` on every page; `rel="site.standard.document"` on pages with an entry in the data file |
| Data file | `_data/standard_site.json` | URL → AT-URI map, written by the publish step in CI, gitignored; absent locally and on branches (document tags simply don't render) |
| CI wiring | `.github/workflows/jekyll.yml` (header comment is the authoritative doc) | Every branch: validate, build, and every built-site check. Branches other than main: blocking preview, no secrets. Main only: publish → rebuild with tags → the `publication`, `html`, `feeds`, and `links` checks again → compare with the first build → deploy → `.well-known` smoke test |
| Secret | `BSKY_APP_PASSWORD` repo secret | App password (created without DM access) for the owner's account |

## Path derivation (must match Jekyll exactly)

- Posts: `/blog/<slug>/` where the filename slug is **slugified**
  (underscores → hyphens, lowercased). Permalink pinned in
  `_config.yml` (`permalink: /blog/:slug/`).
- Books: `/books/<filename-stem>/` **verbatim** (underscores kept).
  Permalink pinned (`collections: books: permalink: /books/:path/`).
- The CI cross-check (`blog publish validate --site-dir`) enforces the match in
  both directions on every branch, so drift fails loudly pre-publish.

## Routine operations

- **New post or book review**: nothing extra — the next main deploy
  creates its record. Front-matter rules that affect records are in
  [Content Authoring](content-authoring.md).
- **Edit a post**: the record updates automatically (`putRecord` with
  compare-and-swap; unmanaged fields like `bskyPostRef` survive).
- **Edit the site title, description, or URL** in `_config.yml`: the next
  sync updates the publication record with a compare-and-swap on the `cid`
  that `getRecord` returned. If that update is needed and the `cid` is
  missing, the sync stops rather than risk a non-atomic overwrite. An
  `InvalidSwap` error means the record changed on the PDS after it was read;
  rerun.
- **Delete/rename a post**: CI warns (`::warning::` annotation) about
  the orphaned record. Clean up manually from the checkout:
  `uv run --locked --project _scripts python -m blog.atproto._admin delete-orphans`
  lists the orphans. Add `--yes` to delete them. See
  [Credentials](#credentials).
- **Local preview** (no credentials): `just preview-publish`.
  It never logs in, even when `BSKY_*` is set. It reads the publication
  and document records through the public `getRecord` and `listRecords`
  endpoints, using the DID in `standard_site.publication_uri`. Its client
  refuses every write, so it cannot change the PDS, and it writes no
  file. It prints the plan and ends with the
  `created=… updated=… unchanged=… orphaned=…` line. Branch CI runs the
  same preview, as the blocking **Preview AT Protocol publish** step, on
  every push to a branch other than `main`.
- **PDS outage blocking a deploy**: run the workflow manually
  (Actions tab) with `skip_publish: true`.
- **PDS outage failing branch CI**: the branch preview reads
  bsky.social, so an outage fails it. Rerun the job once bsky.social
  recovers. `main` does not run the preview, so deploys are not affected.
- **Rotate the secret**: new app password at bsky.app → Settings →
  App Passwords (no DM access) → update the `BSKY_APP_PASSWORD` repo
  secret. Nothing else changes.

## Credentials

- **Preview.** It needs no credentials. Never export `BSKY_*` to run it.
- **Writes.** `_admin publish` writes, and runs only in CI on `main` with the
  `BSKY_APP_PASSWORD` repo secret. For any other write, add a
  `workflow_dispatch` input in the style of `skip_publish`, so the secret
  stays in GitHub and the run is logged.
- **Manual local writes.** `delete-orphans` and `init-publication` always
  log in, `delete-orphans` without `--yes` included. For a command that
  must write from a laptop, such as `delete-orphans --yes` or
  `init-publication`, give the secret to that one command only. Use your
  password manager's run-with-secrets wrapper, or
  `BSKY_APP_PASSWORD="$(pass show …)" uv run …`. Do not `export` it in an
  interactive shell, and do not put it in a `.env` file in the repository.
- **Which password.** Always use an app password, never the account
  password. Bluesky app passwords cannot be limited to reading, so treat
  one as full write access, and revoke any app password created for
  one-off local use.
- **Ambient credentials.** The client ignores `~/.netrc`, `$NETRC`, and
  proxy environment variables (`trust_env = False`). Requests would
  otherwise send a matching `.netrc` entry, replacing the bearer token and
  adding Basic auth to the preview's public reads.

## Gotchas

- Record keys are TIDs assigned by the PDS — AT-URIs are **not**
  predictable at build time; that's why the data file exists and why
  the PDS is queried (`listRecords`) instead of committing URIs.
- `actions/upload-pages-artifact` drops dot-prefixed files unless
  `include-hidden-files: true` — that flag is load-bearing for
  `.well-known` (it was silently dropped on the first deploy).
- The future-document cutoff matches Jekyll's `future: false`: posts and
  book reviews dated after `site.time` get no page and no record. Both
  compare whole timestamps, not dates. A bare date is midnight in the site
  timezone (`America/Los_Angeles`; the `SITE_TZ` constant in `publish.py`
  must track `_config.yml`'s `timezone:` key). An unquoted YAML timestamp
  without an offset is UTC; a quoted timestamp without an offset uses the
  site timezone. Explicit offsets are kept. `document_instant` accepts ISO
  timestamps and raises on unsupported formats rather than guess. Shared
  fixtures in `_scripts/tests/fixtures/atproto_dates.json` are checked by
  both the Python publisher tests and a real Jekyll build in
  `_tests/test_atproto_dates.rb`.
- **One cutoff time per CI run.** The `build` job's **Fix the build time**
  step fixes one UTC `time:` before the first build and writes it to a
  config overlay. Both Jekyll builds read that overlay, and both
  `validate --site-dir` cross-checks and `_admin publish` take the same instant
  through `--site-time`. Without it, a document that becomes due between
  two steps gets a record without a page, or a page without a record, and
  the cross-check fails. The `test` job's validate and the branch preview
  capture the current clock once per document scan: they have no built
  site to agree with. To reproduce a CI cutoff locally, build with the same
  `time:` overlay and pass the same `--site-time` to `validate`.
- **A sync checks everything before it writes anything.** It validates every
  local document, reads every remote record, and decides each change. An
  invalid document, a failed read, a duplicate remote path, or a missing
  `cid` on a record that it would overwrite therefore stops it with no
  record changed. A record that is already correct needs no `cid`. The
  preview prints the same decisions. A write can still fail after earlier
  writes succeeded. The error names the record, and says so if the
  connection closed before the PDS answered, because the change may have
  been made. Rerun to continue.
- **The data file is written only by a sync that succeeds.** A failed sync
  (any PDS error, invalid document, or swap conflict) raises before the
  write and leaves `_data/standard_site.json` as it was; a preview never
  writes it. In CI the file does not exist before the publish step, so a
  failed publish fails the `build` job and nothing deploys. Records created
  before the failure are found by `listRecords` on the next run and mapped
  then; no cleanup is needed. The sync state machine in
  `_scripts/tests/test_atproto_publish_properties.py` asserts this.
- **An empty local corpus is refused.** When the posts and books
  directories yield no documents, a sync raises
  `no local documents found` before any write and keeps the data file,
  the same guard `delete-orphans` uses. Without it, an existing but empty
  directory would mark every remote record as an orphan and write `{}`,
  removing every document link tag from the deployed site.
- Other apps (Leaflet, pckt) may write `site.standard.document`
  records into the same PDS collection; everything here is scoped by
  `site == publication_uri` and must stay that way.
