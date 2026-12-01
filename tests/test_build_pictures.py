"""Per-language pictures, tested at the build entry point: talk folder + language -> output folder."""
import shutil

import pytest
from conftest import PRESENTED_FR
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

import build

# Show-order slide numbers of the two pictures whose labels are in French on
# the presented deck: the context bridge and the smart intern.
BRIDGE, INTERN = 18, 19


def pictures(deck):
    """Each slide's pictures, as {show-order slide number: [image bytes]}.

    Leaves out the closing slide's first picture, the Attendee page QR code,
    which every build generates (see test_build_qr.py).
    """
    found = {
        number: [shape.image.blob for shape in slide.shapes if shape.shape_type == MSO_SHAPE_TYPE.PICTURE]
        for number, slide in enumerate(Presentation(deck).slides, 1)
    }
    found[len(found)] = found[len(found)][1:]
    return found


def test_french_build_has_the_presented_french_pictures_byte_for_byte_but_the_attendee_page_qr(talk, tmp_path):
    out = build.build(talk, "fr", tmp_path / "out")

    built, presented = pictures(out), pictures(PRESENTED_FR)
    assert built[BRIDGE] and built[INTERN]
    assert built == presented


def test_a_replacement_picture_is_used_and_a_picture_without_one_stays_english(talk, tmp_path):
    english = pictures(talk / "deck.pptx")
    replacement = tmp_path / "bridge.png"
    replacement.write_bytes(b"\x89PNG\r\n\x1a\n" + b"a replacement picture")
    folder = talk / "translations" / "fr" / "pictures"
    folder.mkdir()
    shutil.copyfile(replacement, folder / "image2.png")

    out = build.build(talk, "fr", tmp_path / "out")

    built = pictures(out)
    assert built[BRIDGE] == [replacement.read_bytes()]
    assert built[INTERN] == english[INTERN]
    assert {n: p for n, p in built.items() if n != BRIDGE} == {
        n: p for n, p in english.items() if n != BRIDGE
    }


def test_a_replacement_for_a_picture_the_deck_lacks_fails_the_build_and_is_named(talk, tmp_path):
    folder = talk / "translations" / "fr" / "pictures"
    folder.mkdir()
    (folder / "image99.png").write_bytes(b"\x89PNG\r\n\x1a\n")

    with pytest.raises(build.UnknownPictures) as error:
        build.build(talk, "fr", tmp_path / "out")

    assert "image99.png" in str(error.value)
    assert not (tmp_path / "out" / "talk.pptx").exists()
