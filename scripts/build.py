"""Builds one language of a talk from its English sources.

Usage: python scripts/build.py <talk folder> <language | all> <output folder>
Example: python scripts/build.py talks/solving-problems-with-an-ai-agent fr dist/fr
         python scripts/build.py talks/solving-problems-with-an-ai-agent all dist

The talk folder holds the English Deck source (deck.pptx), the address of each
language's Attendee page (attendee-pages.json, which also lists the
languages), one translation file per language
(translations/<language>/deck.json) and each language's full PDF
(pdf/<language>/<talk>.pdf, exported by PowerPoint with
scripts/export-pdfs.py). The output folder gets, under the same names in
every language:

- <talk>.pptx: the English source for "en", otherwise the source with every
  text run translated and every format property kept. In every language the
  closing slide's first QR code opens that language's Attendee page.
- <talk>.pdf: the committed full PDF.
- <talk>-web.pdf: a light copy of it for phones.
- index.html: the Attendee page, from the English template page.html and
  translations/<language>/page.json, with the step prompts and the exercise
  taken from this language's built Deck (see page.py).

A picture with words in it may have a replacement in one language:
translations/<language>/pictures/<name> replaces the Deck source's picture of
that name (its file name in the PPTX's ppt/media folder, for example
image2.png). A picture without a replacement stays the English one.

Fails, naming each English string, when the translation file lacks one;
naming each replacement for a picture the Deck source does not have; and
naming the export command when a full PDF was not exported from the current
sources (each PDF records a fingerprint of them).
"""
import hashlib
import io
import json
import posixpath
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

import cv2
import numpy as np
import pymupdf
import segno

import deck_text
import page

# Today's QR code style: navy on white, error level M, 24 px modules, 4-module border.
QR_STYLE = {"scale": 24, "border": 4, "dark": "#10233F", "light": "#FFFFFF"}
# Part of every full PDF's fingerprint. Bump it with any change to how the
# PPTX is built (this file, deck_text.py, QR_STYLE), so every committed PDF
# goes stale and is exported again (see TRANSLATING.md, "The PDFs").
FINGERPRINT_VERSION = "1"
FINGERPRINT_PREFIX = "sources-sha256:"


class MissingTranslations(Exception):
    def __init__(self, talk, lang, missing):
        lines = [f"  {location}: {text!r}" for location, text in missing]
        super().__init__(
            f"{talk / 'translations' / lang / 'deck.json'} lacks {len(missing)} English "
            f"string(s) of the Deck source:\n" + "\n".join(lines) +
            f"\nFill them in with: python scripts/translate.py {talk} {lang} (see TRANSLATING.md)"
        )


class UnknownPictures(Exception):
    def __init__(self, folder, unknown, known):
        super().__init__(
            f"{folder} replaces picture(s) the Deck source does not have: {', '.join(unknown)}\n"
            f"The Deck source's pictures are: {', '.join(sorted(known))}"
        )


def picture_files(talk, lang):
    """{picture name: bytes} in translations/<language>/pictures/, by name; {} without that folder."""
    folder = Path(talk) / "translations" / lang / "pictures"
    if not folder.is_dir():
        return {}
    return {f.name: f.read_bytes() for f in sorted(folder.iterdir()) if not f.name.startswith(".")}


def replacement_pictures(talk, lang):
    """{picture name: bytes} for one language, each checked against the Deck source's pictures."""
    replacements = picture_files(talk, lang)
    known = deck_text.pictures(talk / "deck.pptx")
    unknown = [name for name in replacements if name not in known]
    if unknown:
        raise UnknownPictures(talk / "translations" / lang / "pictures", unknown, known)
    return replacements


def attendee_pages(talk):
    """{language: Attendee page address} for every language of a talk, English first."""
    return json.loads((Path(talk) / "attendee-pages.json").read_text())


def languages(talk):
    """Every language of a talk, English first, from attendee-pages.json."""
    return list(attendee_pages(talk))


def attendee_page(talk, lang):
    """The address of a language's Attendee page, from the talk's attendee-pages.json."""
    return attendee_pages(talk)[lang]


def qr_picture(address):
    """A QR code for address in today's style, as PNG bytes."""
    buf = io.BytesIO()
    segno.make(address, error="m", boost_error=False).save(buf, kind="png", **QR_STYLE)
    return buf.getvalue()


def qr_text(data):
    """What a picture (image bytes) decodes to as a QR code, or "" when it is not one."""
    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    return cv2.QRCodeDetector().detectAndDecode(image)[0] if image is not None else ""


def attendee_page_qr(talk, lang):
    """{picture name: bytes} replacing the closing slide's first QR code with one for the Attendee page."""
    source = talk / "deck.pptx"
    pictures = deck_text.last_slide_pictures(source)
    first = next((name for name, data in pictures if qr_text(data)), None)
    if first is None:
        raise ValueError(f"{source}: the closing slide has no QR code to point at the Attendee page")
    return {first: qr_picture(attendee_page(talk, lang))}


def build(talk, lang, out):
    talk, out = Path(talk), Path(out)
    source = talk / "deck.pptx"
    deck = out / f"{talk.name}.pptx"
    if lang == "en":
        qr = attendee_page_qr(talk, lang)
        out.mkdir(parents=True, exist_ok=True)
        deck_text.write_deck(source, deck, pictures=qr)
        return deck
    translations = json.loads((talk / "translations" / lang / "deck.json").read_text())
    missing = [
        (location, text)
        for location, text, context in deck_text.read_runs(source)
        if deck_text.lookup(translations, text, context) is None
    ]
    if missing:
        raise MissingTranslations(talk, lang, missing)
    pictures = replacement_pictures(talk, lang) | attendee_page_qr(talk, lang)
    out.mkdir(parents=True, exist_ok=True)

    def translate(location, root):
        for t, context in deck_text.runs(root):
            t.text = deck_text.lookup(translations, t.text, context)

    deck_text.write_deck(source, deck, translate, pictures)
    return deck


def fingerprint(talk, lang):
    """A hash of every source a language's Deck is built from.

    The English Deck source, the Attendee page address, and for other
    languages the translation file and replacement pictures. Bump
    FINGERPRINT_VERSION when the build itself changes what it makes.
    """
    talk = Path(talk)
    sources = [("version", FINGERPRINT_VERSION.encode()),
               ("deck.pptx", (talk / "deck.pptx").read_bytes()),
               ("attendee page", attendee_page(talk, lang).encode())]
    if lang != "en":
        sources.append(("deck.json", (talk / "translations" / lang / "deck.json").read_bytes()))
        sources += [(f"pictures/{name}", data) for name, data in picture_files(talk, lang).items()]
    digest = hashlib.sha256()
    for name, data in sources:
        digest.update(f"{name}\0{len(data)}\0".encode())
        digest.update(data)
    return digest.hexdigest()


def pdf_path(talk, lang):
    """Where a language's full PDF is committed: <talk>/pdf/<language>/<talk>.pdf."""
    talk = Path(talk)
    return talk / "pdf" / lang / f"{talk.name}.pdf"


def recorded_fingerprint(pdf):
    """The source fingerprint a full PDF records in its keywords, or None."""
    keywords = pymupdf.open(pdf).metadata.get("keywords") or ""
    return keywords[len(FINGERPRINT_PREFIX):] if keywords.startswith(FINGERPRINT_PREFIX) else None


def record_fingerprint(pdf, value):
    """Write a source fingerprint into a full PDF's keywords, in place."""
    doc = pymupdf.open(pdf)
    doc.set_metadata(doc.metadata | {"keywords": FINGERPRINT_PREFIX + value})
    doc.saveIncr()


def check_pdf(talk, lang):
    """The committed full PDF of a language, if it was exported from the current sources."""
    pdf = pdf_path(talk, lang)
    if not pdf.is_file():
        raise StalePdf(talk, lang, pdf, "is missing")
    if recorded_fingerprint(pdf) != fingerprint(talk, lang):
        raise StalePdf(talk, lang, pdf, "was not exported from the current sources")
    return pdf


def closing_qr_addresses(deck):
    """The addresses the QR codes on a built Deck's closing slide open, in shape order."""
    return [text for text in (qr_text(data) for _, data in deck_text.last_slide_pictures(deck)) if text]


def attendee_page_links(talk, lang):
    """Each language of the talk as {code, address, href}, href relative to lang's Attendee page."""
    pages = attendee_pages(talk)
    here = urlparse(pages[lang]).path
    out = []
    for code, address in pages.items():
        there = urlparse(address).path
        href = posixpath.relpath(there, here) + ("/" if there.endswith("/") else "")
        out.append({"code": code, "address": address, "href": href})
    return out


def build_outputs(talk, lang, out):
    """A language's output folder.

    <talk>.pptx, the full <talk>.pdf, the light <talk>-web.pdf and
    index.html, the Attendee page, whose prompts and exercise come from the
    built Deck and whose GhosType link is the closing slide's second QR code.
    """
    talk, out = Path(talk), Path(out)
    pdf = check_pdf(talk, lang)
    page.translations(talk, lang)  # fails before anything is written
    deck = build(talk, lang, out)
    shutil.copyfile(pdf, out / pdf.name)
    web = out / f"{talk.name}-web.pdf"
    subprocess.run(
        [sys.executable, str(Path(__file__).with_name("build-web-pdf.py")), str(out / pdf.name), str(web)],
        check=True, stdout=subprocess.DEVNULL,
    )
    instructions, exercise_prompt = page.exercise(deck)
    address = attendee_page(talk, lang)
    ghostype = [a for a in closing_qr_addresses(deck) if a != address]
    if len(ghostype) != 1:
        raise ValueError(f"{deck}: expected the GhosType QR code beside the Attendee page's on the closing slide")
    page.render(talk, lang, out, {
        "address": address,
        "languages": attendee_page_links(talk, lang),
        "steps": page.steps(deck),
        "exercise": instructions,
        "exercise_prompt": exercise_prompt,
        "ghostype": ghostype[0],
        "files": {"web": web.name, "pptx": deck.name, "pdf": pdf.name},
    })
    return out


class StalePdf(Exception):
    def __init__(self, talk, lang, pdf, problem):
        super().__init__(
            f"{pdf} {problem}. On a Mac with PowerPoint, export every language's PDF "
            f"again and commit them:\n  python scripts/export-pdfs.py {talk}"
        )


# The failures a build reports by name, without a traceback.
BUILD_ERRORS = (MissingTranslations, UnknownPictures, StalePdf, page.MissingPageTranslations)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    talk, lang, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    try:
        for each in languages(talk) if lang == "all" else [lang]:
            print(build_outputs(talk, each, out / each if lang == "all" else out))
    except BUILD_ERRORS as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
