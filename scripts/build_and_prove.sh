#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AInvirion - Xpertians
#
# Build the image and prove it. Called by BOTH workflow jobs -- the one that only checks, and the
# one that publishes -- so the thing that gets pushed went through exactly the same proof as the
# thing a pull request showed green, rather than a second copy of it that can drift.
#
# Usage: scripts/build_and_prove.sh <image-ref>
set -euo pipefail

IMAGE="${1:?usage: build_and_prove.sh <image-ref>}"
: "${TRIVY:?TRIVY must be set, pinned by digest}"

# A scanner decides whether we ship, so it is pinned like anything else we run. Checked here rather
# than trusted, because a tag silently becomes a different scanner.
case "$TRIVY" in
  *@sha256:*) ;;
  *) echo "TRIVY must be pinned by digest, got '$TRIVY'" >&2; exit 1 ;;
esac

docker build --pull \
  --label "org.opencontainers.image.revision=${GITHUB_SHA:-local}" \
  --label "org.opencontainers.image.source=https://github.com/${GITHUB_REPOSITORY:-local}" \
  -t "$IMAGE" images/postgres

# Before the scan and before any push: a build that succeeded proves the compiler ran, not that
# `CREATE EXTENSION vector` works. Finding that out after a push means a digest nobody should use.
./scripts/self_test.sh "$IMAGE"

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
docker save "$IMAGE" -o "$work/image.tar"
# CRITICAL,HIGH deliberately: the checker selects CRITICAL itself from the report, so the gate's
# meaning does not live in this flag, and the wider report is there to read.
docker run --rm -v "$work:/scan:ro" "$TRIVY" image \
  --scanners vuln --severity CRITICAL,HIGH --format json \
  --timeout 20m --input /scan/image.tar > "$work/report.json"
python3 -I scripts/check_criticals.py "$work/report.json" security/image-baseline.json
