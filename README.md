# oaf-postgres

PostgreSQL 16 with the [pgvector](https://github.com/pgvector/pgvector) extension, built on a base
that somebody patches.

## Why this exists

OpenAgenticFramework's release pinned `pgvector/pgvector:0.8.0-pg16`, a convenience image published
by the extension's own project. It is not rebuilt against current Debian, and it was the worst image
in the release by both measures. Measured 2026-12-21, one scanner and one advisory database
throughout:

| image | CRITICAL+HIGH | critical | of those, no fix published anywhere |
|---|---|---|---|
| `pgvector/pgvector:0.8.0-pg16` | 143 | 13 | — |
| `pgvector/pgvector:0.8.1-pg16` — the newest tag | 101 | 10 | 3 |
| **this image** | **69** | **4** | **3** |

The middle row is the whole of what a pin can buy: 0.8.1 is the newest tag and still carries ten.
That points at the image rather than at the pin.

**This image scores exactly what its base scores**, so the pgvector build adds nothing. Three of the
four criticals have no published fix on any base, and the fourth is the Go standard library compiled
into `gosu`, which upstream fixes by shipping a gosu built on a newer Go. So four is close to the
floor, and the part that matters is not the one-time drop: the official `postgres` image is rebuilt
regularly, so the count goes **down** on its own, which is the thing the old pin had stopped doing.

Background: [OpenAgenticFramework#191](https://github.com/OpenAgenticFramework/OpenAgenticFramework/issues/191).

## Why `-bookworm` and not the default tag

`postgres:16` is now Debian 13, which moves **glibc from 2.36 to 2.41**. Collation ordering is a
glibc property, so that base would require `REINDEX` on collation-dependent indexes in every
existing installation. It gets to 2 criticals instead of 4, and it is a migration rather than a
patch.

`postgres:16-bookworm` keeps glibc at 2.36, so an existing `pgdata` volume and its indexes are read
unchanged. `scripts/self_test.sh` **asserts the glibc version**, so moving to a base with a
different one fails the build rather than happening quietly. If that move is ever wanted, change
`GLIBC_EXPECTED` in the workflow in the same commit and put the migration in the pull request.

## What is checked, and when

Every pull request builds the image and then proves it, in this order, before anything is published:

- **`scripts/self_test.sh`** runs the built image. `CREATE EXTENSION vector` must succeed and report
  the expected version, a real distance query must return the right row, an `hnsw` index must build,
  the server major and the glibc version must be what we expect, and **no build toolchain may remain
  in the final image**. A `docker build` that succeeds proves the compiler ran; it does not prove the
  extension works, and that failure would otherwise surface at bootstrap on somebody's installation.
- **`scripts/check_criticals.py`** compares the image's distinct critical advisories against
  `security/image-baseline.json` and fails when the count is worse. A count that nothing compares is
  a count nobody reads. It reports "could not look" as its own status rather than as a pass.

## Publishing

A push to `main` pushes the image **by digest** to `ghcr.io/openagenticframework/oaf-postgres`.
Nowhere else. There is no `workflow_dispatch`: this workflow publishes, and a dispatch must not be
able to publish.

The job's summary prints the line to paste into the glue `release.yaml`. Pin the **digest**, never
the tag.

## Updating the extension

Bump `PGVECTOR_VERSION` in `images/postgres/Dockerfile` and `PGVECTOR_VERSION_EXPECTED` in the
workflow, in the same commit. The self-test fails if they disagree.

Note that a newer image does **not** upgrade the extension inside a database that already exists —
`pg_extension.extversion` stays where bootstrap left it until something runs
`ALTER EXTENSION vector UPDATE`. That belongs to the bootstrap, and is tracked in
[oaf-api#163](https://github.com/OpenAgenticFramework/oaf-api/issues/163).

## Licence

Apache-2.0 — see `LICENSE`. The base image and pgvector are fetched at build time, are not vendored
here, and are governed by their own licences; see `NOTICE`.
