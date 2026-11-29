# DISKCACHE in zopyx.surveyjs — Role & Usage

In-depth outline of every disk-cache usage site in this add-on, based on the
actual code (`monitoring.py`, `browser/services/auth.py`,
`browser/embed_security.py`, `interfaces.py`, `browser/views.py`) and the
verified inventory in the `plone-zeo-sqlite-concurrency` skill
(`references/zopyx-diskcache-inventory.md`).

## Overview

`diskcache-oxide==0.5.8` (`setup.py` `install_requires`; also in the `test`
extra) is a SQLite-backed key-value cache with a diskcache-compatible API and
a Rust engine. It replaces `python-diskcache`, which has had no commits since
2023 and receives no fixes. The add-on routes all three production cache
stores through the shared facade in `src/zopyx/surveyjs/kv.py`; each site
still opens/uses/closes its own `KVStore` instance. The production selection
is the `diskcache` backend (the config value kept its name), while the facade
also provides SQL-backed implementations for SQLite, DuckDB, PostgreSQL and
MySQL. Every disk store is a SQLite database (`diskcache-oxide.sqlite` plus
`-wal`/`-shm` sidecars), so all three inherit SQLite's concurrency
characteristics (one writer at a time, WAL journaling, busy_timeout, "not for
network filesystems").

| # | Store               | Module                       | Character |
|---|---------------------|------------------------------|-----------|
| 1 | Auth/token cache    | `browser/services/auth.py`   | security-critical |
| 2 | Embed token cache   | `browser/embed_security.py`  | security-critical |
| 3 | Monitoring store    | `monitoring.py`              | analytics / rate limit |

## Configuration

The cache backend is configured independently from survey result storage. The
`result_storage_backend` setting controls where submissions are stored and does
**not** select the KV backend.

| Setting | Default | Meaning |
|---|---|---|
| `kv_cache_backend` | `diskcache` | `diskcache` for local SQLite-backed storage via the oxide engine, or `rdbms` for the SQL facade |
| `kv_cache_directory` | `var/surveyjs-cache` | Base directory for the disk store; relative paths are resolved against `INSTANCE_HOME` |
| `kv_cache_database_uri` | empty | SQLAlchemy URI used by the RDBMS backend |
| `kv_cache_lock_timeout_seconds` | `5.0` | Disk-store lock timeout; `0` is valid and means no waiting |

### Diskcache backend

With the default settings, the three stores use separate directories:

```text
$INSTANCE_HOME/var/surveyjs-cache/
├── auth/
├── embed/
└── monitoring/
```

Each directory is a store containing `diskcache-oxide.sqlite` and possible
`-wal`/`-shm` sidecars, plus one-hex-pair folders for values of 64 KiB or
more. Relative paths are anchored to `INSTANCE_HOME`, not the
process working directory. This is important because Zope clients may start
with different current directories. New store directories are created with
mode `0700`.

The historical `authenticity_token_cache_path` setting remains supported when
it contains an explicitly customized path. The historical default
`var/token_cache.db` is migrated logically to the configured `kv_cache_directory`
layout; it is not used as a CWD-relative path by the new code.

### RDBMS backend

Select `rdbms` when the cache must be shared by multiple application servers:

```text
kv_cache_backend = rdbms
kv_cache_database_uri = postgresql+psycopg2://user:password@dbhost/surveyjs
```

The URI may use PostgreSQL, MySQL, SQLite or DuckDB where supported by the
facade. PostgreSQL or MySQL are recommended for multi-server deployments;
SQLite remains a single-host database and does not become cluster-safe merely
by being selected as an RDBMS URI. A dedicated KV URI is required; there is no
implicit fallback to the result database.

All configured stores can share one SQL database. `NamespacedKVStore` prefixes
keys with `auth:`, `embed:` or `monitoring:` so keys from independent stores
cannot collide. The SQL table is `survey_kv_store`. SQL values are JSON encoded
rather than pickled, so values must be JSON-compatible.

### Operational selection examples

Single-host development or deployment:

```text
kv_cache_backend = diskcache
kv_cache_directory = var/surveyjs-cache
```

Multi-server deployment with an existing results database:

```text
result_storage_backend = rdbms
# Result storage URI
database_uri = postgresql+psycopg2://user:password@dbhost/surveyjs

# Explicit KV selection; do not rely on result_storage_backend
kv_cache_backend = rdbms
kv_cache_database_uri = postgresql+psycopg2://user:password@dbhost/surveyjs
```

If `kv_cache_database_uri` is empty while `kv_cache_backend` is `rdbms`,
the configuration is rejected. Cache initialization therefore fails closed
at security call sites rather than silently using the result database.

Remote PostgreSQL connections must specify `sslmode=require`, `verify-ca` or
`verify-full`. Remote MySQL connections must include explicit TLS options such
as `ssl_ca`; local database connections are not forced through this policy.
Supported PostgreSQL drivers are `psycopg` and `psycopg2`; supported MySQL
drivers are `pymysql` and `mysqlconnector`.

The monitoring dashboard exposes credential-free backend diagnostics and
process-local counters such as opened stores, SQL retries and expired entries
removed. Diagnostics include backend, host, port, database and TLS status, but
never passwords, full credential-bearing URIs or cached values.

## 1) Auth / token cache (`browser/services/auth.py`)

**Purpose.** Three security functions: authenticity-token replay
protection, issued-token bookkeeping, and cached "trusted access" token
state.

**Path** (`interfaces.py`, `auth.py`): the legacy
`authenticity_token_cache_path` is still accepted when explicitly customized.
Otherwise the configured KV directory is used at
`$INSTANCE_HOME/var/surveyjs-cache/auth` by default. The store is opened via
`get_configured_kv_store(settings, "auth", ...)`.

**Lifecycle pattern.** Every operation opens a fresh facade store and closes it in a
`finally`-block (`_token_cache()` at `auth.py:88-95`). A failed open returns
`None`; callers then decide fail-closed or fail-open.

The facade adds the physical namespace prefix `auth:` to these keys; callers
continue to use the logical keys shown below.

**Key namespaces + TTLs**

- `issued:<token>` (`auth.py:111-113, 141`) — value `"ISSUED"`, TTL 24 h.
  Written when an authenticity token is generated (`build_auth_token`).
  Bookkeeping only — nothing validates against it.
- `received:<token>` (`auth.py:115-117, 398-408`) — value `"RECEIVED"`,
  TTL 24 h. Written with `cache.add()` — the **atomic replay-protection
  marker**. `add()` returns `True` only if the key did not already exist; a
  `False` return means the exact same token was submitted before → HTTP
  403 `auth_token_replay` (`auth.py:400-408`). The marker outlives the
  request's transaction, so it is released again when the attempt aborts
  (`kv.release_key_on_abort()`): Zope re-runs `save_poll` after a ZODB
  `ConflictError` and the retry must not see the aborted attempt's own
  marker (issue #35).
- `trusted:<token>` (`auth.py:44-46, 162-169`) — value = metadata dict,
  TTL = per-form `trusted_access_ttl_hours` (default 168 h,
  `auth.py:48-55`). Metadata: `form_id`, `form_version`, `issued_at`,
  `expires_at`, `state`. Used by `trusted` (cached) access mode only.
  Revocation is modeled by rewriting `state` to `"REVOKED"` — checked at
  `auth.py:198-206`.

**Operations used**

- `cache.set(key, value, expire=...)` → issuance + trusted metadata
- `cache.add(key, value, expire=...)` → atomic replay markers
- `cache.get(key)` → trusted metadata lookup

The deliberately distinct primitives matter: `set()` for
"write/overwrite", `add()` for "insert only if absent" — `add()` is the
replay-protection primitive and is atomic across processes (diskcache's
own file locking).

**Fail-closed behavior**

- `require_auth_token` (`auth.py:386-396`): cache unavailable → HTTP 503
  `auth_service_unavailable`, request **rejected** (replay protection must
  not silently degrade).
- `_require_trusted_access_cached` (`auth.py:172-184`): cache unavailable
  → HTTP 503 `trusted_access_cache_unavailable`.

**Role in request flow.** Called from `browser/views.py`:
`get_form_json` (`views.py:505-506` `_require_trusted_access`) and
`save_poll` (`views.py:766-769` trusted access + auth token).
Editors/Managers bypass; direct-DOM embed submissions use the embed token
stack instead (`views.py:673-764`).

## 2) Embed token cache (`browser/embed_security.py`)

**Purpose.** Direct DOM Embedding: token metadata for tracking/revocation
plus one-time-use enforcement (anti-replay for embed JWTs).

**Path** (`embed_security.py`): the configured KV directory is used at
`$INSTANCE_HOME/var/surveyjs-cache/embed` by default. The cache is opened via
`get_configured_kv_store(settings, "embed")`; there is no longer a CWD-based
hardcoded path. The `embed:` namespace prefix is applied by the facade.

**Key namespaces + TTLs**

- `embed_token:<jti>` (`embed_security.py:247-258`) — value = metadata
  dict `{survey_uid, origin, issued_at, expires_at, used: False}`, TTL =
  token TTL + 60 s (tokens live 60-3600 s; `generate_embed_token` clamps
  at line 228). Written on token issuance; informational / revocation
  tracking.
- `embed_token_used:<jti>` (`embed_security.py:328-330`) — value `True`,
  TTL 1 h. One-time marker written with `cache.add()` in
  `mark_token_used()`. `add()` semantics again: `True` = first use
  (allowed), `False` = replay.

**Fail-closed behavior.** `mark_token_used`
(`embed_security.py:313-333`): cache unavailable → returns `False` →
`views.py:840-845` rejects the submission ("fail-closed: deny rather than
allow replay").

**Role in request flow** (`views.py` `save_poll`, lines 673-764, 840-845):
embedded clients send `X-Embed-Token`; the view validates origin allowlist
+ JWT signature (`validate_embed_token`), and **after the full submission
pipeline succeeds** marks the `jti` used via `mark_token_used(jti)`. The
one-time mark is the last gate before the response is accepted.

## 3) Monitoring store (`monitoring.py`)

**Purpose.** Submission statistics (dashboard time series), per-form
breakdowns, processing-time latency buckets, and rate limiting. Pure
analytics plus an optional rate-limit gate.

**Path** (`monitoring.py`): the configured KV directory is used at
`$INSTANCE_HOME/var/surveyjs-cache/monitoring` by default. The store is opened
via `get_configured_kv_store(settings, "monitoring")`; the old site-specific
CWD/temp-directory fallback is no longer used for normal initialization. The
`monitoring:` namespace prefix is applied by the facade.

**Key namespaces** (`monitoring.py:27-31`) **+ TTL**

- `sub:<YYYYMMDDHHMM>` — global per-minute submission buckets
- `form:<uid>:<YYYYMMDDHHMM>` — per-form per-minute buckets
- `duration:<YYYYMMDDHHMM>` — global per-minute latency buckets
- `form-duration:<uid>:<...>` — per-form latency buckets
- `global:stats` — defined, reserved

All entries expire after 25 h (`monitoring.py:186, 260`) so every time
window (5 m…24 h) is fully covered.

**Operations used**

- read-modify-write counters: `cache.get(key, {})` → mutate dict →
  `cache.set(key, data, expire=25h)` (`_increment_counter` lines 146-189,
  `_record_duration_bucket` lines 227-262). **NOT ATOMIC** — get/modify/set
  loses updates under concurrent clients (known weakness; classified as
  "may be in-memory").
- `cache.iterkeys()` full scans for aggregation: `get_submission_stats`
  (lines 442, 486, 552, 592), `_get_form_time_series` (line 350),
  `_get_form_breakdown` (line 552), `cleanup_old_data` (line 723). The
  dashboard reads are O(keys) scans, not indexed queries.
- `cache.delete(key)` in `cleanup_old_data` (line 739).

**Fail-open behavior.** Monitoring **never** breaks submissions:
`record_submission` (lines 98-100) and `record_submission_duration`
(line 199) silently return when the cache is unavailable;
`_increment_counter` catches everything (lines 188-189);
`check_rate_limit` returns `(True, {"error": ...})` — i.e. rate limiting
**fails open** (lines 662-663): it degrades to allowing everything when
the cache is missing.

**Role in request flow.** `record_submission` runs as an event subscriber
on the submission event; `record_submission_duration` is called from
`save_poll` right after the event fires (`views.py:888-890`).
`check_rate_limit` is the hook for the rate-limiting concept
(`docs/limitations.rst`; not yet wired as a hard gate).

## Cross-cutting: what the disk engine gives the app

- **Persistent TTL storage without Redis**: expiry is enforced by the
  engine (an expired entry is gone for every read, `len()` and iteration);
  values are msgpack-encoded and never unpickled, while SQL facade
  values are JSON encoded.
- **Atomic `add()`** = the anti-replay primitive used in BOTH security
  stores (`received:`, `embed_token_used:`). This is the single most
  important API choice in the codebase.
- **Multi-process safety on one host**: the engine's file locking makes
  `add()` atomic across Zope clients sharing the same store directory.
- **SQLite defaults**: WAL is on by default, the size limit is 1 GiB, the
  lock timeout is 60 s and the write-ahead log trims itself — so WAL is
  correctly in force for all three stores without explicit PRAGMA code. A
  maintenance thread in each process removes expired entries every five
  minutes.

## Known weaknesses / concurrency semantics (verified, ZEO-relevant)

1. **Legacy custom paths**: an explicitly customized
   `authenticity_token_cache_path` is still honored for compatibility. New
   deployments should use `kv_cache_directory`, which is anchored to
   `INSTANCE_HOME`.
2. **Non-atomic counters**: monitoring increments are get/modify/set →
   lost updates under concurrent clients. Use atomic counter operations if
   counts must be exact.
3. **Multi-server with the disk backend**: local disk stores remain per-host.
   Replay markers, trusted-token revocation/expiry and embed one-time markers
   are not globally consistent across hosts. Select `rdbms` with PostgreSQL
   or MySQL for shared semantics.
4. **SQL migration semantics**: switching from the disk backend to RDBMS does
   not migrate existing cache entries. Existing trusted or embed tokens must
   be reissued after a backend switch; expired informational entries can
   simply be discarded.
5. **No compatibility with python-diskcache data**: 1.0b5 and earlier wrote
   `cache.db`; the oxide engine writes `diskcache-oxide.sqlite` and never
   opens the old file. The first start after an upgrade begins cold, so
   trusted and embed tokens issued before it must be reissued, and the
   monitoring history restarts. Keep the old directories until a rollback is
   no longer needed.

## Security classification (durable+shared vs in-memory)

**MUST stay durable + shared** (disk or Redis, never process-local
memory):

- `received:` replay markers
- `trusted:` trusted-access state (revocation/expiry)
- `embed_token_used:` one-time markers

**MAY be in-memory** without safety loss:

- monitoring counters/buckets/stats (analytics; disk only buys dashboard
  history across restarts)
- `issued:` markers, `embed_token:` metadata (informational)

## Tests & docs

- `tests/test_kv.py` runs the full contract against the disk store wrapper
  (`DiskCacheStoreTests`), including the multi-process `add()` race and the
  thread race; `tests/test_integration_views.py` reads the `auth:` markers
  through `get_kv_store(...)` rather than a raw library object, so the
  integration coverage is engine-independent.
- Docs: `docs/security.rst`, `docs/survey-options.rst` (trusted TTL
  field), `docs/global-options.rst`, `docs/limitations.rst` ("Multi-server
  and container deployments"; "Rate limiting" uses the same counters),
  `docs/installation.rst` (Python 3.14 floor).
  Older analysis docs under `docs/old/` also reference the old library.
- Dependency declared in `setup.py` `install_requires` and the `test` extra,
  pinned to `diskcache-oxide==0.5.8`. `python_requires` is `>=3.14` because
  the engine publishes CPython 3.14/3.15 wheels only.

## Bottom line

The disk engine is load-bearing for **security** (replay protection and
one-time-use via atomic `add()`, fail-closed) and for **analytics**
(monitoring counters, fail-open). Its main risk surface in production is
path resolution (cwd dependence) and per-server divergence in multi-server
ZEO setups — both tracked in issue #33 / `docs/limitations.rst`.
