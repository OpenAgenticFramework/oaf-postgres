# PostgreSQL 16 with the pgvector extension, built on the official postgres image.
#
# Why we build this at all: the convenience image we used to pin, pgvector/pgvector:0.8.1-pg16,
# is not rebuilt against current Debian. Measured 2026-12-21 with the same scanner and advisory
# database: 101 CRITICAL+HIGH advisories, 10 of them critical, against 69/4 for this base. The
# extension is a documented build and the base is rebuilt regularly, so owning the build is what
# buys the patched base.
#
# -bookworm deliberately, not the default tag. The default tag is Debian 13 and moves glibc from
# 2.36 to 2.41; collation ordering is a glibc property, so that base would require REINDEX on
# every existing installation. bookworm keeps glibc at 2.36, so an existing pgdata volume and its
# indexes are read unchanged.
FROM postgres:16-bookworm

ARG PGVECTOR_VERSION=v0.8.1
# The commit that tag pointed at when this was pinned. A git tag is a mutable pointer: whoever can
# move it can change what we compile into the database image, and `--depth 1 --branch <tag>` would
# fetch whatever it points at today. Verified after the clone, before anything is built.
ARG PGVECTOR_COMMIT=778dacf20c07caf904557a88705142631818d8cb

# Build dependencies are installed, used and purged in ONE layer: a later `apt-get purge` in its
# own layer leaves the compiler in the image's history and in its advisory count.
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        build-essential \
        ca-certificates \
        git \
        postgresql-server-dev-16; \
    git clone --branch "${PGVECTOR_VERSION}" --depth 1 \
        https://github.com/pgvector/pgvector.git /tmp/pgvector; \
    cd /tmp/pgvector; \
    test "$(git rev-parse HEAD)" = "${PGVECTOR_COMMIT}" \
      || { echo "pgvector ${PGVECTOR_VERSION} is $(git rev-parse HEAD), not ${PGVECTOR_COMMIT}: the tag moved" >&2; exit 1; }; \
    # OPTFLAGS="" because -march=native would tie the image to this builder's CPU.
    make OPTFLAGS=""; \
    make install; \
    cd /; \
    rm -rf /tmp/pgvector; \
    apt-get purge -y --auto-remove \
        build-essential \
        git \
        postgresql-server-dev-16; \
    rm -rf /var/lib/apt/lists/*

# Proven at build time rather than trusted: the control file the extension is created from must be
# where Postgres looks for it, or `CREATE EXTENSION vector` fails at bootstrap on a customer's
# install instead of here.
RUN test -f /usr/share/postgresql/16/extension/vector.control \
 && test -f "$(pg_config --pkglibdir)/vector.so"
