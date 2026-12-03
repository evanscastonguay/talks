"""The Deck's two QR codes, tested at the build entry point: talk folder + language -> output folder.

The title slide's opens the Attendee page and the closing slide's the
Walkthrough, each in the Deck's language, with its address printed below.
"""
import json

import cv2
import numpy as np
import pytest
from conftest import deck_text
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

import build

GHOSTYPE = "https://chromewebstore.google.com/detail/ghostype-quickprompts-for/oigaibkppeamhdagigbnleokjolbdmfa"
ATTENDEE_PAGES = {
    "en": "https://evanscastonguay.github.io/talks/en/",
    "fr": "https://evanscastonguay.github.io/talks/fr/",
}
WALKTHROUGHS = {
    "en": "https://docs.ghostype.ca/example",
    "fr": "https://docs.ghostype.ca/exemple",
}
CAPTIONS = {"en": "Slides and prompts", "fr": "Diapos et demandes"}
TITLE, CLOSING = 0, -1


def qr_pictures(deck, slide):
    """The QR code pictures of one slide, as (shape, what it decodes to), in shape order."""
    found = []
    for shape in Presentation(deck).slides[slide].shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            image = cv2.imdecode(np.frombuffer(shape.image.blob, np.uint8), cv2.IMREAD_COLOR)
            text = cv2.QRCodeDetector().detectAndDecode(image)[0]
            if text:
                found.append((shape, text))
    return found


def qr_codes(deck, slide):
    return [text for _, text in qr_pictures(deck, slide)]


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_title_slide_has_one_qr_code_for_the_attendee_page_captioned_with_its_address(talk, tmp_path, lang):
    out = build.build(talk, lang, tmp_path / "out")

    assert qr_codes(out, TITLE) == [ATTENDEE_PAGES[lang]]
    text = deck_text(out)[TITLE]["slide"]
    assert CAPTIONS[lang] in text
    assert ATTENDEE_PAGES[lang] in text
    assert text.index(CAPTIONS[lang]) < text.index(ATTENDEE_PAGES[lang])


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_closing_slide_has_one_qr_code_for_the_walkthrough_with_its_address(talk, tmp_path, lang):
    out = build.build(talk, lang, tmp_path / "out")

    assert qr_codes(out, CLOSING) == [WALKTHROUGHS[lang]]
    assert WALKTHROUGHS[lang] in deck_text(out)[CLOSING]["slide"]


@pytest.mark.parametrize("slide", [TITLE, CLOSING])
def test_each_address_is_printed_below_its_qr_code(talk, tmp_path, slide):
    out = build.build(talk, "en", tmp_path / "out")

    [(qr, address)] = qr_pictures(out, slide)
    [label] = [s for s in Presentation(out).slides[slide].shapes if s.has_text_frame and s.text_frame.text == address]
    assert label.top >= qr.top + qr.height
    assert label.left <= qr.left and label.left + label.width >= qr.left + qr.width


def test_the_english_source_and_the_translations_hard_code_no_address(talk, tmp_path):
    addresses = {
        "en": {"attendee page": "https://example.org/talk/en/", "walkthrough": "https://example.org/try",
               "ghostype": GHOSTYPE},
        "fr": {"attendee page": "https://example.org/talk/fr/", "walkthrough": "https://example.org/essai",
               "ghostype": GHOSTYPE},
    }
    (talk / "addresses.json").write_text(json.dumps(addresses))

    for lang in ("en", "fr"):
        out = build.build(talk, lang, tmp_path / lang)
        assert qr_codes(out, TITLE) == [addresses[lang]["attendee page"]]
        assert qr_codes(out, CLOSING) == [addresses[lang]["walkthrough"]]
        assert addresses[lang]["attendee page"] in deck_text(out)[TITLE]["slide"]
        assert addresses[lang]["walkthrough"] in deck_text(out)[CLOSING]["slide"]


@pytest.mark.parametrize("slide", [TITLE, CLOSING])
def test_both_qr_codes_keep_todays_size_and_colours(talk, tmp_path, slide):
    out = build.build(talk, "fr", tmp_path / "out")

    [(qr, _)] = qr_pictures(out, slide)
    assert (qr.width, qr.height) == (2240280, 2240280)
    image = cv2.imdecode(np.frombuffer(qr.image.blob, np.uint8), cv2.IMREAD_COLOR)
    colours = {tuple(int(c) for c in bgr[::-1]) for bgr in np.unique(image.reshape(-1, 3), axis=0)}
    assert colours == {(0x10, 0x23, 0x3F), (0xFF, 0xFF, 0xFF)}  # navy on white
