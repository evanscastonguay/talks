"""The closing slide's QR codes, tested at the build entry point: talk folder + language -> output folder."""
import cv2
import numpy as np
import pytest
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

import build

GHOSTYPE = "https://chromewebstore.google.com/detail/ghostype-quickprompts-for/oigaibkppeamhdagigbnleokjolbdmfa"
ATTENDEE_PAGES = {
    "en": "https://evanscastonguay.github.io/talks/en/",
    "fr": "https://evanscastonguay.github.io/talks/fr/",
}


def closing_qr_codes(deck):
    """What each picture on the deck's last slide decodes to, in shape order ('' if not a QR code)."""
    slide = Presentation(deck).slides[-1]
    found = []
    for shape in slide.shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            image = cv2.imdecode(np.frombuffer(shape.image.blob, np.uint8), cv2.IMREAD_COLOR)
            found.append(cv2.QRCodeDetector().detectAndDecode(image)[0])
    return [text for text in found if text]


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_the_closing_qr_codes_open_the_attendee_page_then_ghostype(talk, tmp_path, lang):
    out = build.build(talk, lang, tmp_path / "out")

    assert closing_qr_codes(out) == [ATTENDEE_PAGES[lang], GHOSTYPE]


def test_the_attendee_page_qr_code_keeps_todays_frame_and_colours(talk, tmp_path):
    out = build.build(talk, "fr", tmp_path / "out")

    qr = [s for s in Presentation(out).slides[-1].shapes if s.shape_type == MSO_SHAPE_TYPE.PICTURE][0]
    assert (qr.left, qr.top, qr.width, qr.height) == (7269480, 1965960, 2240280, 2240280)
    image = cv2.imdecode(np.frombuffer(qr.image.blob, np.uint8), cv2.IMREAD_COLOR)
    colours = {tuple(int(c) for c in bgr[::-1]) for bgr in np.unique(image.reshape(-1, 3), axis=0)}
    assert colours == {(0x10, 0x23, 0x3F), (0xFF, 0xFF, 0xFF)}  # navy on white
