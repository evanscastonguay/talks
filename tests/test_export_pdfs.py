"""The PowerPoint export command, run only on a Mac with PowerPoint: python -m pytest -m powerpoint.

CI never runs it (pytest.ini leaves the powerpoint marker out by default).
"""
import shutil
import subprocess
import sys

import pymupdf
import pytest
from conftest import ROOT
from test_pdfs import TALK

import build

pytestmark = [
    pytest.mark.powerpoint,
    pytest.mark.skipif(sys.platform != "darwin", reason="PowerPoint for Mac only"),
]


def test_the_export_command_writes_a_pdf_that_matches_its_sources(tmp_path):
    talk = shutil.copytree(TALK, tmp_path / TALK.name)
    shutil.rmtree(talk / "pdf")

    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "export-pdfs.py"), str(talk), "fr"],
        capture_output=True, text=True, timeout=900,
    )

    assert result.returncode == 0, result.stderr
    pdf = build.check_pdf(talk, "fr")
    doc = pymupdf.open(pdf)
    assert len(doc) == 32
    assert "Clarifier" in "".join(page.get_text() for page in doc)  # live text, not pictures of pages
    assert not (talk / "pdf" / "en").exists()
