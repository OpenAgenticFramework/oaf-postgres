#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AInvirion - Xpertians
"""Fail when the image carries more critical advisories than the baseline allows.

The reason this repository exists is that the image we used to pin stopped being rebuilt, so its
advisory count drifted upward with nobody watching. A count that nothing compares is a count
nobody reads, so this is the comparison, and it runs on every pull request.

    check_criticals.py <trivy-report.json> <baseline.json>

Exit 0 when the count is at or below the allowance, 1 when it is worse, 2 when the question could
not be answered -- which is deliberately NOT the same as a pass.
"""
from __future__ import annotations

import json
import sys


def advisories(doc) -> set[str]:
    """Distinct advisory ids.

    One advisory reported against several packages is ONE advisory. Counting records instead would
    make the number move with the image's package list rather than with its exposure, so a rebuild
    that split a package into two would read as a regression.
    """
    out = set()
    for result in doc.get("Results") or []:
        for v in result.get("Vulnerabilities") or []:
            out.add(v["VulnerabilityID"])
    return out


def allowance(doc) -> int:
    """The baseline's count, or a refusal.

    A value that is not a count is not a permissive default -- it is a comparison that silently
    never fires. `json.loads` accepts `NaN` and `Infinity`, and `1e999` decodes to `inf` with no
    extension needed; no finite count can ever exceed positive infinity. `True` is an `int` in
    Python, so booleans are excluded by name rather than by type.
    """
    value = doc["critical"]
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"'critical' is {value!r}, which is not a count")
    return value


def main(argv) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        report = json.load(open(argv[1]))
        base = json.load(open(argv[2]))
        allowed = allowance(base)
    except (OSError, json.JSONDecodeError, KeyError, ValueError) as e:
        # Could not look. Reported as its own status rather than as a pass, because "the scanner
        # wrote nothing I can read" and "the image is clean" produce the same silence otherwise.
        print(f"cannot answer: {type(e).__name__} {e}", file=sys.stderr)
        return 2

    found = advisories(report)
    print(f"{len(found)} critical advisories, baseline allows {allowed}")
    for cve in sorted(found):
        print(f"  {cve}")

    if len(found) > allowed:
        print(f"\nWORSE THAN BASELINE: {len(found)} criticals against an allowance of {allowed}.",
              file=sys.stderr)
        print("Either the base regressed, or this change raises what we ship. Say which in the "
              "pull request before changing the baseline.", file=sys.stderr)
        return 1
    if len(found) < allowed:
        print(f"::notice::{allowed - len(found)} fewer than the baseline. Lower it in "
              f"{argv[2]} so the ratchet holds the new number.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
