"""The Deck build, tested at its entry point: talk folder + language -> output folder."""
import zipfile

import pytest
from conftest import PRESENTED_FR, deck_text
from pptx import Presentation
from test_build_qr import ATTENDEE_PAGES, WALKTHROUGHS

import build


def zip_parts(path):
    with zipfile.ZipFile(path) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def test_english_build_is_the_english_source_but_for_its_qr_codes_and_their_addresses(talk, tmp_path):
    out = build.build(talk, "en", tmp_path / "out")

    assert out.name == "talk.pptx"
    built, source = zip_parts(out), zip_parts(talk / "deck.pptx")
    assert built.keys() == source.keys()
    pictures = [name for name in built if name.startswith("ppt/media/") and built[name] != source[name]]
    assert len(pictures) == 2  # the Attendee page and Walkthrough QR codes
    addresses = {ATTENDEE_PAGES["en"], WALKTHROUGHS["en"]}
    printed = [[("" if p in addresses else p) for p in slide["slide"]] for slide in deck_text(out)]
    assert printed == [slide["slide"] for slide in deck_text(talk / "deck.pptx")]


def written(paragraphs):
    return [p for p in paragraphs if p]


def test_french_build_has_the_text_of_the_presented_french_deck_but_its_new_title_and_closing(talk, tmp_path):
    out = build.build(talk, "fr", tmp_path / "out")

    built, presented = deck_text(out), deck_text(PRESENTED_FR)
    assert len(built) == len(presented) == 32
    for number, (b, p) in enumerate(zip(built, presented), 1):
        assert b["notes"] == p["notes"], f"slide {number} notes"
        if number not in (1, 32):
            assert b["slide"] == p["slide"], f"slide {number}"
    # Title: the presented text, then the Attendee page QR code's caption and address.
    assert written(built[0]["slide"]) == written(presented[0]["slide"]) + [
        "Diapos et demandes", ATTENDEE_PAGES["fr"],
    ]
    # Closing: the Walkthrough's address replaces the labels of the two presented QR codes.
    assert written(built[-1]["slide"]) == [
        "Transmettez votre\x0bcompréhension.",
        "Obtenez des résultats.",
        WALKTHROUGHS["fr"],
        "Merci à C. Dufort, G. Ing, W. Bille, M.-M. Corrigan et G. Mathias",
    ]


def edit_english(talk, old, new):
    """Change one run of the English Deck source, as the maintainer would in PowerPoint."""
    deck = Presentation(talk / "deck.pptx")
    for slide in deck.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for r in p.runs:
                        if r.text == old:
                            r.text = new
    deck.save(talk / "deck.pptx")


def test_french_build_fails_and_names_a_changed_english_string(talk, tmp_path):
    edit_english(talk, "AI does not always learn", "AI does not always learn from data")

    with pytest.raises(build.MissingTranslations) as error:
        build.build(talk, "fr", tmp_path / "out")

    assert "AI does not always learn from data" in str(error.value)
    assert not (tmp_path / "out" / "talk.pptx").exists()
