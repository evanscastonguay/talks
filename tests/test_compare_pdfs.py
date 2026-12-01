"""Tests for scripts/compare-pdfs.py, driven through its command line.

Run: python -m pytest tests/test_compare_pdfs.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymupdf

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "compare-pdfs.py"


def make_pdf(path, pages, dx=0, dy=0, font="helv"):
    """Write a slide-shaped PDF; each page holds the given lines of text."""
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page(width=1376, height=768)
        for i, line in enumerate(lines):
            page.insert_text((80 + dx, 160 + dy + i * 90), line, fontsize=60, fontname=font)
    doc.save(path)


def compare(ref, cand, out, *extra):
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(ref), str(cand), str(out), *extra],
        capture_output=True, text=True,
    )


class ComparePdfs(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.ref = self.dir / "ref.pdf"
        self.out = self.dir / "out"
        self.slides = [["Explorer", "Clarifier"], ["Definir", "Comparer"], ["Planifier"]]
        make_pdf(self.ref, self.slides)

    def report(self):
        return json.loads((self.out / "report.json").read_text())

    def test_identical_pdfs_score_zero_with_a_side_by_side_per_page(self):
        result = compare(self.ref, self.ref, self.out)
        self.assertEqual(result.returncode, 0, result.stderr)
        pages = self.report()["pages"]
        self.assertEqual([p["page"] for p in pages], [1, 2, 3])
        self.assertEqual([p["score"] for p in pages], [0, 0, 0])
        for p in pages:
            self.assertTrue((self.out / p["image"]).is_file())
        self.assertTrue((self.out / "contact-sheet.png").is_file())
        self.assertTrue((self.out / "report.md").is_file())

    def test_a_missing_line_fails_the_threshold_and_names_its_page(self):
        cand = self.dir / "cand.pdf"
        make_pdf(cand, [self.slides[0], ["Definir"], self.slides[2]])
        result = compare(self.ref, cand, self.out, "--threshold", "0.1")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("page 2: ", result.stdout)
        self.assertEqual(self.report()["failing"], [2])

    def test_text_in_a_substituted_font_fails_the_threshold(self):
        cand = self.dir / "cand.pdf"
        make_pdf(cand, self.slides, font="tiro")
        result = compare(self.ref, cand, self.out, "--threshold", "0.1")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(self.report()["failing"], [1, 2, 3])

    def test_a_two_pixel_shift_passes_the_threshold(self):
        cand = self.dir / "cand.pdf"
        make_pdf(cand, self.slides, dx=2, dy=2)
        result = compare(self.ref, cand, self.out, "--threshold", "0.1")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.report()["failing"], [])

    def test_the_report_lists_the_fonts_each_candidate_page_uses(self):
        cand = self.dir / "cand.pdf"
        make_pdf(cand, [self.slides[0], self.slides[1], []], font="tiro")
        compare(self.ref, cand, self.out)
        fonts = [p["fonts"] for p in self.report()["pages"]]
        self.assertEqual(fonts, [["Times-Roman"], ["Times-Roman"], []])

    def test_different_page_counts_fail(self):
        cand = self.dir / "cand.pdf"
        make_pdf(cand, self.slides[:2])
        result = compare(self.ref, cand, self.out)
        self.assertEqual(result.returncode, 2)
        self.assertIn("3 pages", result.stderr)
        self.assertIn("2 pages", result.stderr)


if __name__ == "__main__":
    unittest.main()
