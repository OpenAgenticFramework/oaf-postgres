# oaf-postgres

PostgreSQL 16 with [pgvector](https://github.com/pgvector/pgvector), built and published by this
project.

## Why this repository exists

OpenAgenticFramework needs a Postgres image with pgvector in it. It used to pin
`pgvector/pgvector:0.8.0-pg16`, a convenience image published by the extension's project. That image
is not rebuilt against current Debian, so we could not get security fixes into it and could not ask
anyone to.

Building it ourselves means we control the base, we can rebuild when a fix is published, and the
advisory count is ours to answer for. Measured 2026-12-21, one scanner and one advisory database
throughout:

| image | CRITICAL+HIGH | critical |
|---|---|---|
| `pgvector/pgvector:0.8.0-pg16` | 143 | 13 |
| `pgvector/pgvector:0.8.1-pg16` — their newest tag | 101 | 10 |
| this image | 69 | 4 |

The four remaining criticals are all in the base and none has a fix we can apply: three have no
published Debian fix for any suite, and the fourth is the Go standard library compiled into `gosu`,
which upstream fixes by rebuilding it. The base image is rebuilt regularly, so rebuilding this one
picks those fixes up.

Background: [OpenAgenticFramework#191](https://github.com/OpenAgenticFramework/OpenAgenticFramework/issues/191).

## Why `-bookworm` and not the default tag

`postgres:16` is now Debian 13, which moves **glibc from 2.36 to 2.41**. Collation ordering is a
glibc property, so that base requires `REINDEX` on collation-dependent indexes in every existing
installation. It carries 2 criticals instead of 4; the difference is a migration, not a patch.

`postgres:16-bookworm` keeps glibc at 2.36, so an existing `pgdata` volume and its indexes are read
unchanged. `scripts/self_test.sh` asserts the glibc version, so changing to a base with a different
one fails the build. To make that move, change `GLIBC_EXPECTED` in the workflow in the same commit
and put the migration in the pull request.

## What is checked

Every pull request builds the image, then runs, in this order:

- **`scripts/self_test.sh`** against the built image: `CREATE EXTENSION vector` succeeds and reports
  the expected version, a distance query returns the right row, an `hnsw` index builds, the server
  major and glibc versions are as expected, and no build toolchain remains in the final image. A
  successful `docker build` proves the compiler ran, not that the extension works.
- **`scripts/check_criticals.py`** compares the image's critical advisories against
  `security/image-baseline.json`, which lists the accepted advisory ids and the reason for each. The
  run fails on any critical that is not in that list.

## Publishing

A push to `main` pushes the image **by digest** to `ghcr.io/openagenticframework/oaf-postgres`. The
job summary prints the line to paste into the framework's `release.yaml`. Pin the digest, not the
tag.

There is no `workflow_dispatch`, and `packages: write` is held only by the publish job, which runs
only on a push to `main`.

## Updating

Bump `PGVECTOR_VERSION` and `PGVECTOR_COMMIT` in `images/postgres/Dockerfile` and
`PGVECTOR_VERSION_EXPECTED` in the workflow, in the same commit. Get the commit with
`git ls-remote https://github.com/pgvector/pgvector.git refs/tags/<tag>`. The self-test fails if the
version and the expectation disagree.

A newer image does not upgrade the extension inside a database that already exists:
`pg_extension.extversion` stays where bootstrap left it until something runs
`ALTER EXTENSION vector UPDATE`. That belongs to the bootstrap and is tracked in
[oaf-api#163](https://github.com/OpenAgenticFramework/oaf-api/issues/163).

## Development

| What | Command |
|---|---|
| Build | `docker build -t oaf-postgres:local images/postgres` |
| Self-test | `PGVECTOR_VERSION_EXPECTED=0.8.1 PG_MAJOR_EXPECTED=16 GLIBC_EXPECTED=2.36 ./scripts/self_test.sh oaf-postgres:local` |
| Tests for the advisory check | `python3 -I -m unittest discover -s tests -q` |
| Everything CI runs | `TRIVY=<pinned ref from the workflow> ./scripts/build_and_prove.sh oaf-postgres:local` |

## Licence

Apache-2.0 — see [LICENSE](LICENSE). The base image and pgvector are fetched at build time, are not
vendored here, and are governed by their own licences; see [NOTICE](NOTICE).
