#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AInvirion - Xpertians
"""Fail when the image carries a critical advisory the baseline has not accepted.

The reason this repository exists is that the image we used to pin stopped being rebuilt, so its
advisory count drifted upward with nobody watching. A count that nothing compares is a count nobody
reads, so this is the comparison, and it runs on every pull request.

    check_criticals.py <trivy-report.json> <baseline.json>

Exit 0 when every critical advisory is one the baseline accepts, 1 when any is not, and 2 when the
question could not be answered -- which is deliberately NOT the same as a pass.
"""
from __future__ import annotations

import json
import re
import sys

ADVISORY_ID = re.compile(r"^[A-Z][A-Z0-9]*-[A-Za-z0-9.\-]+$")


class CannotAnswer(Exception):
    """The report or the baseline does not support any verdict."""


def advisories(doc) -> set[str]:
    """Distinct critical advisory ids, or a refusal.

    Distinct IDS, not records. One advisory reported against several packages is ONE advisory, and
    counting records would make the number move with the image's package list rather than with its
    exposure -- so a rebuild that split a package into two would read as a regression.

    A clean answer needs POSITIVE evidence that an operating-system package scan happened.
    `{"Results": []}` and `{}` otherwise yield an empty set, which is indistinguishable from an
    image with nothing wrong in it: a scanner that fell over, scanned the wrong input, or could not
    identify the base would then PASS this gate. Measured on a real report, the evidence is a schema
    version, an identified OS family, and a Result of class `os-pkgs`.
    """
    if doc.get("SchemaVersion") is None:
        raise CannotAnswer("the report has no SchemaVersion, so it is not a scanner report")
    family = (doc.get("Metadata") or {}).get("OS", {}).get("Family")
    if not family:
        raise CannotAnswer("the report identifies no OS family, so no package scan happened")
    results = doc.get("Results")
    if not isinstance(results, list) or not results:
        raise CannotAnswer("the report has no results at all, so nothing was examined")
    if not any(isinstance(r, dict) and r.get("Class") == "os-pkgs" for r in results):
        raise CannotAnswer(
            f"the report has no os-pkgs result for {family}, so the operating-system packages "
            f"-- which is where every advisory this gate exists for lives -- were not scanned")
    # Severity is selected HERE, not by a --severity flag in the workflow. Trusting the flag means
    # the gate's meaning lives in another file: widen it there and this would compare every HIGH
    # against a baseline of four criticals; narrow it and this compares nothing. The report says
    # what each advisory is, so the report is what decides.
    found = set()
    for result in results:
        for v in result.get("Vulnerabilities") or []:
            if v["Severity"] == "CRITICAL":
                found.add(v["VulnerabilityID"])
    return found


def accepted(doc) -> dict[str, str]:
    """The advisories the baseline accepts, and why each.

    A set rather than a count, so a substitution cannot hide: with an allowance of four, one
    advisory being fixed and a different one appearing leaves the count at four and the new one
    passes in silence.

    Every reason must be a non-empty string. An accepted advisory with no reason is an entry nobody
    can re-evaluate later, which is how a temporary acceptance becomes permanent.
    """
    value = doc["critical"]
    if not isinstance(value, dict):
        raise CannotAnswer(f"'critical' is {type(value).__name__}, not an object of id: reason")
    for key, reason in value.items():
        if not ADVISORY_ID.match(key):
            raise CannotAnswer(f"{key!r} does not look like an advisory id")
        if not isinstance(reason, str) or not reason.strip():
            raise CannotAnswer(f"{key!r} is accepted with no reason given")
    return value


def main(argv) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        report = json.load(open(argv[1]))
        base = json.load(open(argv[2]))
        allowed = accepted(base)
        found = advisories(report)
    except (OSError, json.JSONDecodeError, KeyError, TypeError, AttributeError,
            ValueError, CannotAnswer) as e:
        # Could not look. Its own status, never a pass: "the scanner wrote nothing I can read" and
        # "the image is clean" produce the same silence otherwise.
        print(f"cannot answer: {type(e).__name__} {e}", file=sys.stderr)
        return 2

    print(f"{len(found)} critical advisories; the baseline accepts {len(allowed)}")
    for cve in sorted(found):
        print(f"  {cve}{'' if cve in allowed else '   <- NOT ACCEPTED'}")

    gone = sorted(set(allowed) - found)
    if gone:
        print(f"::notice::{len(gone)} accepted advisory(ies) are no longer present: "
              f"{', '.join(gone)}. Remove them from {argv[2]} so the baseline keeps meaning "
              f"something.")

    new = sorted(found - set(allowed))
    if new:
        print(f"\nNOT ACCEPTED BY THE BASELINE: {', '.join(new)}", file=sys.stderr)
        print("Either the base regressed, or this change raises what we ship. Decide which, say so "
              "in the pull request, and only then add the id with its reason.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
