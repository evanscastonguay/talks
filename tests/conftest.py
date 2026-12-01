import shutil
import sys
from pathlib import Path

import pytest
from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(ROOT / "scripts"))

# Today's French deck, as presented on 2026-12-01. Never published from here.
PRESENTED_FR = FIXTURES / "presented-fr-2026-12-01.pptx"
# The English Deck source and French translation file as first made from it.
BOOTSTRAP_TALK = FIXTURES / "bootstrap-talk"


@pytest.fixture
def talk(tmp_path):
    """A writable copy of the bootstrap talk folder."""
    return Path(shutil.copytree(BOOTSTRAP_TALK, tmp_path / "talk"))


def _shape_paragraphs(shapes):
    for shape in shapes:
        if shape.shape_type == 6:  # group
            yield from _shape_paragraphs(shape.shapes)
        if shape.has_text_frame:
            yield from (p.text for p in shape.text_frame.paragraphs)
        if getattr(shape, "has_table", False) and shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    yield from (p.text for p in cell.text_frame.paragraphs)


def deck_text(path):
    """Each slide's paragraphs and its speaker notes' paragraphs, read with python-pptx."""
    slides = []
    for slide in Presentation(path).slides:
        notes = []
        if slide.has_notes_slide:
            notes = list(_shape_paragraphs(slide.notes_slide.shapes))
        slides.append({"slide": list(_shape_paragraphs(slide.shapes)), "notes": notes})
    return slides
