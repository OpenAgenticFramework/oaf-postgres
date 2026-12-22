# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 AInvirion - Xpertians
"""The comparison that decides whether this image ships.

Written against the mutations that would otherwise survive: a count that only ever passes, a
baseline value that disables the comparison, and "I could not look" reported as a pass.
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cc", ROOT / "scripts" / "check_criticals.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


def report(*cves: str, repeats: int = 1) -> dict:
    vulns = [{"VulnerabilityID": c, "Severity": "CRITICAL"} for c in cves for _ in range(repeats)]
    return {"Results": [{"Target": "t", "Vulnerabilities": vulns}]}


class TheComparison(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_it(self, doc, base) -> tuple[int, str, str]:
        r, b = self.root / "r.json", self.root / "b.json"
        r.write_text(json.dumps(doc) if not isinstance(doc, str) else doc)
        b.write_text(json.dumps(base) if not isinstance(base, str) else base)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cc.main(["x", str(r), str(b)])
        return code, out.getvalue(), err.getvalue()

    def test_at_the_baseline_passes(self) -> None:
        code, out, err = self.run_it(report("CVE-1", "CVE-2"), {"critical": 2})
        self.assertEqual(code, 0, out + err)

    def test_below_the_baseline_passes_and_asks_for_it_to_be_lowered(self) -> None:
        # Without this, `>` written as `!=` passes every other test here.
        code, out, err = self.run_it(report("CVE-1"), {"critical": 4})
        self.assertEqual(code, 0, out + err)
        self.assertIn("fewer than the baseline", out)

    def test_worse_than_the_baseline_fails_and_names_the_advisories(self) -> None:
        code, out, err = self.run_it(report("CVE-1", "CVE-2", "CVE-3"), {"critical": 2})
        self.assertEqual(code, 1, out + err)
        self.assertIn("WORSE THAN BASELINE", err)
        self.assertIn("CVE-3", out)

    def test_one_advisory_reported_against_three_packages_is_one_advisory(self) -> None:
        # Counting records rather than ids would make the number move with the image's package
        # list rather than its exposure, so splitting a package would read as a regression.
        code, out, err = self.run_it(report("CVE-1", repeats=3), {"critical": 1})
        self.assertEqual(code, 0, out + err)
        self.assertIn("1 critical advisories", out)

    def test_an_empty_report_is_zero(self) -> None:
        code, out, err = self.run_it({"Results": []}, {"critical": 4})
        self.assertEqual(code, 0, out + err)
        self.assertIn("0 critical advisories", out)

    def test_an_unreadable_report_is_not_a_pass(self) -> None:
        # "The scanner wrote nothing I can read" and "the image is clean" produce the same silence
        # unless they get different statuses.
        code, out, err = self.run_it("{not json", {"critical": 4})
        self.assertEqual(code, 2, out + err)
        self.assertIn("cannot answer", err)

    def test_a_missing_baseline_key_is_not_a_pass(self) -> None:
        code, out, err = self.run_it(report("CVE-1"), {})
        self.assertEqual(code, 2, out + err)

    def test_an_infinite_allowance_is_refused_rather_than_passing_everything(self) -> None:
        # 1e999 is valid JSON and decodes to inf; no finite count can ever exceed it, so the
        # comparison would never fire while the run still reported a pass.
        code, out, err = self.run_it(report("CVE-1"), '{"critical": 1e999}')
        self.assertEqual(code, 2, out + err)
        self.assertIn("not a count", err)

    def test_nan_is_refused(self) -> None:
        self.assertEqual(self.run_it(report("CVE-1"), '{"critical": NaN}')[0], 2)

    def test_a_boolean_allowance_is_refused(self) -> None:
        # True is an int in Python, so this is excluded by name rather than by type.
        self.assertEqual(self.run_it(report("CVE-1"), '{"critical": true}')[0], 2)

    def test_a_negative_allowance_is_refused(self) -> None:
        self.assertEqual(self.run_it(report("CVE-1"), '{"critical": -1}')[0], 2)

    def test_the_committed_baseline_is_itself_valid(self) -> None:
        # The file this repository actually ships, read with the same validator.
        base = json.loads((ROOT / "security" / "image-baseline.json").read_text())
        self.assertEqual(cc.allowance(base), 4)


if __name__ == "__main__":
    unittest.main()
