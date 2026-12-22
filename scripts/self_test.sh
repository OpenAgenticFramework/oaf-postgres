#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AInvirion - Xpertians
#
# Proves the built image does the job it exists for, in a running container.
#
# A `docker build` that succeeds proves the compiler ran. It does not prove `CREATE EXTENSION
# vector` works, and that failure would otherwise surface at bootstrap on somebody's installation.
# Every assertion here is a thing that, if false, makes the image useless rather than merely
# different -- so each one fails the build.
#
# Usage: scripts/self_test.sh <image>
set -euo pipefail

IMAGE="${1:?usage: self_test.sh <image>}"
NAME="oaf-postgres-self-test-$$-${RANDOM}"
# Postgres refuses to start without a password, and this one exists for the length of this
# container on a throwaway port-less network. It is not a credential for anything.
PW="self-test-only-$$"

cleanup() { docker rm -f "$NAME" >/dev/null 2>&1 || true; }
trap cleanup EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }

docker run -d --name "$NAME" -e POSTGRES_PASSWORD="$PW" "$IMAGE" >/dev/null

ready=
for _ in $(seq 1 60); do
  if docker exec "$NAME" pg_isready -q 2>/dev/null; then ready=yes; break; fi
  sleep 2
done
[ -n "$ready" ] || { docker logs "$NAME" >&2 || true; fail "postgres never became ready"; }

q() { docker exec "$NAME" psql -U postgres -v ON_ERROR_STOP=1 -tAc "$1"; }

# 1. The extension creates, and reports the version this image was built to carry.
want="${PGVECTOR_VERSION_EXPECTED:-0.8.1}"
q "CREATE EXTENSION vector" >/dev/null
got=$(q "SELECT extversion FROM pg_extension WHERE extname='vector'")
[ "$got" = "$want" ] || fail "vector extension is $got, expected $want"
echo "ok   CREATE EXTENSION vector -> $got"

# 2. It actually computes. A control file in the right place and a loadable .so still do not mean
#    the operator class works, and a distance query is the whole reason the extension is here.
q "CREATE TABLE t (id int, v vector(3))" >/dev/null
q "INSERT INTO t VALUES (1,'[1,2,3]'),(2,'[4,5,6]')" >/dev/null
near=$(q "SELECT id FROM t ORDER BY v <-> '[1,2,3]' LIMIT 1")
[ "$near" = "1" ] || fail "nearest-neighbour query returned '$near', expected 1"
echo "ok   a real distance query works"

# 3. An index builds. The extension is pinned for vector search, and the index types are the part
#    a bad build breaks quietly -- a sequential scan answers the query above either way.
q "CREATE INDEX ON t USING hnsw (v vector_l2_ops)" >/dev/null
echo "ok   an hnsw index builds"

# 4. The server major, because an existing pgdata volume is only read unchanged within one major.
major=$(q "SHOW server_version" | cut -d. -f1)
[ "$major" = "${PG_MAJOR_EXPECTED:-16}" ] || fail "server major is $major, expected ${PG_MAJOR_EXPECTED:-16}"
echo "ok   server major $major"

# 5. glibc, because collation ordering is a glibc property: a change here means every existing
#    installation needs REINDEX, which is a migration and not a patch. Asserted so that moving the
#    base to one with a different glibc cannot happen quietly.
glibc=$(docker exec "$NAME" sh -c 'ldd --version | head -1' | grep -oE '[0-9]+\.[0-9]+$')
[ "$glibc" = "${GLIBC_EXPECTED:-2.36}" ] || fail \
  "glibc is $glibc, expected ${GLIBC_EXPECTED:-2.36}. A glibc change alters collation ordering, so
   existing installations would need REINDEX. If that is intended, change GLIBC_EXPECTED in the
   workflow in the same commit and say so, with the migration, in the pull request."
echo "ok   glibc $glibc"

# 6. The toolchain is not in the shipped image. Installed and purged in one layer, so a regression
#    here means somebody split the layer and put a compiler in the release.
for tool in gcc cc git make; do
  if docker exec "$NAME" sh -c "command -v $tool" >/dev/null 2>&1; then
    fail "$tool is present in the final image; the build layer was not purged"
  fi
done
echo "ok   no build toolchain in the final image"

echo "self-test passed for $IMAGE"
