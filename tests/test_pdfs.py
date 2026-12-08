"""The committed full PDFs and the outputs CI builds from them, without PowerPoint.

The full PDFs are exported by PowerPoint on the maintainer's Mac
(python scripts/export-pdfs.py <talk>); these tests check them against the
sources and build each language's output folder from them.
"""
import shutil

import cv2
import numpy as np
import pymupdf
import pytest
from conftest import FIXTURES, ROOT
from test_build_deck import edit_english
from test_build_qr import ATTENDEE_PAGES, WALKTHROUGHS

import build

TALK = ROOT / "talks" / "solving-problems-with-an-ai-agent"
# Today's French PDF, as presented on 2026-12-01. Never published from here.
PRESENTED_FR_PDF = FIXTURES / "presented-fr-2026-12-01.pdf"
LANGUAGES = ["en", "fr"]


def page_pixels(doc, number, width):
    page = doc[number]
    zoom = width / page.rect.width
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    return np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3]


def qr_codes_left_to_right(pixels):
    found, texts, points, _ = cv2.QRCodeDetector().detectAndDecodeMulti(cv2.cvtColor(pixels, cv2.COLOR_RGB2BGR))
    assert found
    return [text for _, text in sorted(zip((p[:, 0].min() for p in points), texts))]


def test_the_talk_lists_english_and_french():
    assert build.languages(TALK) == LANGUAGES


@pytest.mark.parametrize("lang", LANGUAGES)
def test_each_committed_pdf_matches_its_sources(lang):
    pdf = build.check_pdf(TALK, lang)

    assert pdf == TALK / "pdf" / lang / f"{TALK.name}.pdf"


def test_a_changed_english_string_makes_every_pdf_stale_and_names_the_command(tmp_path):
    talk = shutil.copytree(TALK, tmp_path / TALK.name)
    edit_english(talk, "AI does not always learn", "AI does not always learn from data")

    for lang in LANGUAGES:
        with pytest.raises(build.StalePdf) as error:
            build.check_pdf(talk, lang)
        assert "python scripts/export-pdfs.py" in str(error.value)
        assert f"pdf/{lang}/" in str(error.value)


def test_every_french_page_but_the_title_and_closing_looks_like_todays_french_pdf():
    built = pymupdf.open(TALK / "pdf" / "fr" / f"{TALK.name}.pdf")
    presented = pymupdf.open(PRESENTED_FR_PDF)

    assert len(built) == len(presented) == 32
    for number in range(1, 31):  # the title and closing pages have the new QR codes
        a, b = page_pixels(built, number, 1376), page_pixels(presented, number, 1376)
        assert a.shape == b.shape
        difference = np.abs(a.astype(int) - b.astype(int)).mean()
        assert difference < 12, f"page {number + 1}: mean absolute difference {difference:.1f}"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_title_page_opens_the_attendee_page_and_the_closing_page_the_walkthrough(lang):
    doc = pymupdf.open(TALK / "pdf" / lang / f"{TALK.name}.pdf")

    assert qr_codes_left_to_right(page_pixels(doc, 0, 2752)) == [ATTENDEE_PAGES[lang]]
    assert qr_codes_left_to_right(page_pixels(doc, len(doc) - 1, 2752)) == [WALKTHROUGHS[lang]]


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_output_folder_has_the_pptx_the_pdf_a_light_pdf_and_the_attendee_page(lang, tmp_path):
    out = build.build_outputs(TALK, lang, tmp_path / lang)

    assert sorted(f.name for f in out.iterdir()) == [
        "index.html", f"{TALK.name}-web.pdf", f"{TALK.name}.pdf", f"{TALK.name}.pptx",
    ]
    full = pymupdf.open(out / f"{TALK.name}.pdf")
    light = pymupdf.open(out / f"{TALK.name}-web.pdf")
    assert len(light) == len(full) == 32
    assert (out / f"{TALK.name}-web.pdf").stat().st_size < 10 * 1024 * 1024


def test_the_output_folder_is_not_built_from_a_stale_pdf(tmp_path):
    talk = shutil.copytree(TALK, tmp_path / TALK.name)
    edit_english(talk, "AI does not always learn", "AI does not always learn from data")

    with pytest.raises(build.StalePdf):
        build.build_outputs(talk, "en", tmp_path / "out")


@pytest.mark.parametrize("lang, invitation", [
    ("en", "Follow Evans on LinkedIn for practical ways to work with AI."),
    ("fr", "Suivez Evans sur LinkedIn pour des façons concrètes de travailler avec l’IA."),
])
def test_downloaded_pdfs_offer_a_readable_linkedin_invitation_and_clickable_destination(lang, invitation, tmp_path):
    out = build.build_outputs(TALK, lang, tmp_path / lang)

    for suffix in (".pdf", "-web.pdf"):
        closing = pymupdf.open(out / f"{TALK.name}{suffix}")[-1]
        assert invitation in closing.get_text()
        assert "linkedin.com/in/castonguay-evans-a1a2b6/" in closing.get_text()
        profile_links = [link for link in closing.get_links()
                         if link.get("uri") == "https://www.linkedin.com/in/castonguay-evans-a1a2b6/"]
        assert len(profile_links) == 2
