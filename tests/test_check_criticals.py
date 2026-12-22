# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AInvirion - Xpertians
"""The comparison that decides whether this image ships.

Written against the mutations that would otherwise survive. Two of these exist because the first
version of this file got them wrong:

- it asserted that an EMPTY report counts as zero criticals and passes. That encoded the bug: a
  scanner that fell over, scanned the wrong input or could not identify the base produces exactly
  that report, and would have passed this gate. An empty report is now "cannot answer";
- it compared a COUNT. With an allowance of four, one advisory being fixed and a different one
  appearing leaves the count at four and the new one passes in silence. Equal totals hide a swap,
  so the set is what is compared.
"""
from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cc", ROOT / "scripts" / "check_criticals.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

ACCEPTED = {"CVE-1": "because of a measured reason", "CVE-2": "likewise"}


def report(*cves, repeats: int = 1, severity: str = "CRITICAL", results=None, **over) -> dict:
    """A report shaped like a real one: schema version, an identified OS, an os-pkgs result."""
    vulns = [{"VulnerabilityID": c, "Severity": severity} for c in cves for _ in range(repeats)]
    doc = {
        "SchemaVersion": 2,
        "Metadata": {"OS": {"Family": "debian", "Name": "12.15"}},
        "Results": [{"Target": "x (debian 12.15)", "Class": "os-pkgs", "Type": "debian",
                     "Vulnerabilities": vulns}] if results is None else results,
    }
    doc.update(over)
    return doc


class TheComparison(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_it(self, doc, base=None) -> tuple[int, str, str]:
        base = {"critical": ACCEPTED} if base is None else base
        r, b = self.root / "r.json", self.root / "b.json"
        r.write_text(doc if isinstance(doc, str) else json.dumps(doc))
        b.write_text(base if isinstance(base, str) else json.dumps(base))
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cc.main(["x", str(r), str(b)])
        return code, out.getvalue(), err.getvalue()


class WhatTheImageCarries(TheComparison):
    def test_only_accepted_advisories_passes(self) -> None:
        code, out, err = self.run_it(report("CVE-1", "CVE-2"))
        self.assertEqual(code, 0, out + err)

    def test_fewer_than_accepted_passes_and_asks_for_the_baseline_to_be_trimmed(self) -> None:
        # Without this, failing whenever the sets differ in either direction passes everything else.
        code, out, err = self.run_it(report("CVE-1"))
        self.assertEqual(code, 0, out + err)
        self.assertIn("no longer present", out)
        self.assertIn("CVE-2", out)

    def test_an_advisory_the_baseline_does_not_accept_fails_and_names_it(self) -> None:
        code, out, err = self.run_it(report("CVE-1", "CVE-2", "CVE-9"))
        self.assertEqual(code, 1, out + err)
        self.assertIn("NOT ACCEPTED BY THE BASELINE", err)
        self.assertIn("CVE-9", err)

    def test_a_swap_that_keeps_the_count_the_same_still_fails(self) -> None:
        # The whole reason the baseline holds ids rather than a number: two in, two out.
        code, out, err = self.run_it(report("CVE-1", "CVE-9"))
        self.assertEqual(code, 1, out + err)
        self.assertIn("CVE-9", err)

    def test_one_advisory_against_three_packages_is_one_advisory(self) -> None:
        # Counting records rather than ids would move the number with the image's package list
        # rather than its exposure, so splitting a package would read as a regression.
        code, out, err = self.run_it(report("CVE-1", repeats=3), {"critical": {"CVE-1": "reason"}})
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 critical advisories", out)

    def test_a_high_is_not_a_critical(self) -> None:
        # Severity is selected here, not by a --severity flag in the workflow. The report is scanned
        # CRITICAL,HIGH on purpose, so this must not compare a HIGH against the critical baseline.
        code, out, err = self.run_it(report("CVE-9", severity="HIGH"))
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 critical advisories", out)

    def test_a_critical_among_highs_is_still_found(self) -> None:
        # The negative control for the test above: dropping every advisory would pass it.
        doc = report("CVE-9", severity="HIGH")
        doc["Results"][0]["Vulnerabilities"].append(
            {"VulnerabilityID": "CVE-8", "Severity": "CRITICAL"})
        code, out, err = self.run_it(doc)
        self.assertEqual(code, 1, out + err)
        self.assertIn("CVE-8", err)

    def test_an_image_with_no_criticals_at_all_passes(self) -> None:
        code, out, err = self.run_it(report())
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 critical advisories", out)


class WhenTheReportProvesNothing(TheComparison):
    """Each of these is a report that yields an empty set and must NOT read as a clean image."""

    def test_no_results_at_all_cannot_answer(self) -> None:
        code, out, err = self.run_it(report(results=[]))
        self.assertEqual(code, 2, out + err)
        self.assertIn("nothing was examined", err)

    def test_no_os_family_cannot_answer(self) -> None:
        code, out, err = self.run_it(report("CVE-1", Metadata={}))
        self.assertEqual(code, 2, out + err)
        self.assertIn("no OS family", err)

    def test_no_schema_version_cannot_answer(self) -> None:
        doc = report("CVE-1")
        del doc["SchemaVersion"]
        code, out, err = self.run_it(doc)
        self.assertEqual(code, 2, out + err)
        self.assertIn("SchemaVersion", err)

    def test_language_results_only_cannot_answer(self) -> None:
        # Every advisory this gate exists for is in the operating-system packages. A report holding
        # only a Go binary's findings has not looked at them.
        code, out, err = self.run_it(report(results=[
            {"Target": "usr/local/bin/gosu", "Class": "lang-pkgs", "Type": "gobinary",
             "Vulnerabilities": []}]))
        self.assertEqual(code, 2, out + err)
        self.assertIn("os-pkgs", err)

    def test_an_unreadable_report_cannot_answer(self) -> None:
        code, out, err = self.run_it("{not json")
        self.assertEqual(code, 2, out + err)
        self.assertIn("cannot answer", err)

    def test_a_well_formed_report_is_not_refused(self) -> None:
        # The positive control for every refusal above: the evidence check must not reject a real
        # report, or the gate would be red for ever and somebody would delete it.
        self.assertEqual(self.run_it(report("CVE-1", "CVE-2"))[0], 0)


class WhenTheBaselineProvesNothing(TheComparison):
    def test_a_missing_critical_key_cannot_answer(self) -> None:
        self.assertEqual(self.run_it(report("CVE-1"), {})[0], 2)

    def test_a_count_instead_of_a_set_cannot_answer(self) -> None:
        # The shape this file used to use. Refused rather than silently reinterpreted.
        code, out, err = self.run_it(report("CVE-1"), {"critical": 4})
        self.assertEqual(code, 2, out + err)
        self.assertIn("not an object", err)

    def test_an_accepted_advisory_with_no_reason_cannot_answer(self) -> None:
        # An acceptance nobody can re-evaluate is how a temporary one becomes permanent.
        code, out, err = self.run_it(report("CVE-1"), {"critical": {"CVE-1": "  "}})
        self.assertEqual(code, 2, out + err)
        self.assertIn("no reason", err)

    def test_a_key_that_is_not_an_advisory_id_cannot_answer(self) -> None:
        code, out, err = self.run_it(report("CVE-1"), {"critical": {"everything": "reason"}})
        self.assertEqual(code, 2, out + err)
        self.assertIn("advisory id", err)

    def test_the_committed_baseline_is_itself_valid_and_explains_every_entry(self) -> None:
        # The file this repository actually ships, through the same validator.
        base = json.loads((ROOT / "security" / "image-baseline.json").read_text())
        allowed = cc.accepted(base)
        self.assertEqual(len(allowed), 4)
        for cve, reason in allowed.items():
            self.assertGreater(len(reason), 30, f"{cve} is accepted without a real reason")


if __name__ == "__main__":
    unittest.main()
