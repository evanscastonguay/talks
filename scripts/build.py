"""Builds one language of a talk from its English sources.

Usage: python scripts/build.py <talk folder> <language | all> <output folder>
Example: python scripts/build.py talks/solving-problems-with-an-ai-agent fr dist/fr
         python scripts/build.py talks/solving-problems-with-an-ai-agent all dist

The talk folder holds the English Deck source (deck.pptx), each language's
addresses (addresses.json: its Attendee page, its Walkthrough and the
GhosType listing; it also lists the languages), one translation file per language
(translations/<language>/deck.json) and each language's full PDF
(pdf/<language>/<talk>.pdf, exported by PowerPoint with
scripts/export-pdfs.py). The output folder gets, under the same names in
every language:

- <talk>.pptx: the English source for "en", otherwise the source with every
  text run translated and every format property kept. In every language the
  build makes the Deck's two QR codes from that language's addresses and
  prints each address in the empty text box below its QR code: the title
  slide's opens the Attendee page, the closing slide's the Walkthrough. The
  Deck source marks them by shape name (QR_CODES, PRINTED_ADDRESSES); its own
  QR code pictures are placeholders that open no address.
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

import pymupdf
import segno

import deck_text
import page

# Today's QR code style: navy on white, error level M, 24 px modules, 4-module border.
QR_STYLE = {"scale": 24, "border": 4, "dark": "#10233F", "light": "#FFFFFF"}
# The Deck source's shapes the build fills in, by shape name: each QR code
# picture and the text box printing its address, with the key of the address
# in addresses.json.
QR_CODES = {"Attendee page QR code": "attendee page", "Walkthrough QR code": "walkthrough"}
PRINTED_ADDRESSES = {"Attendee page address": "attendee page", "Walkthrough address": "walkthrough"}
# Part of every full PDF's fingerprint. Bump it with any change to how the
# PPTX is built (this file, deck_text.py, QR_STYLE), so every committed PDF
# goes stale and is exported again (see TRANSLATING.md, "The PDFs").
FINGERPRINT_VERSION = "2"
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


def all_addresses(talk):
    """{language: {"attendee page", "walkthrough", "ghostype": address}}, English first, from addresses.json."""
    return json.loads((Path(talk) / "addresses.json").read_text())


def addresses(talk, lang):
    """A language's addresses: {"attendee page", "walkthrough", "ghostype": address}."""
    return all_addresses(talk)[lang]


def attendee_pages(talk):
    """{language: Attendee page address} for every language of a talk, English first."""
    return {lang: each["attendee page"] for lang, each in all_addresses(talk).items()}


def languages(talk):
    """Every language of a talk, English first, from addresses.json."""
    return list(all_addresses(talk))


def attendee_page(talk, lang):
    """The address of a language's Attendee page, from the talk's addresses.json."""
    return addresses(talk, lang)["attendee page"]


def qr_picture(address):
    """A QR code for address in today's style, as PNG bytes."""
    buf = io.BytesIO()
    segno.make(address, error="m", boost_error=False).save(buf, kind="png", **QR_STYLE)
    return buf.getvalue()


def qr_codes(talk, lang):
    """{picture name: bytes}: the Deck source's QR code placeholders, each made for its address."""
    source = talk / "deck.pptx"
    named = deck_text.named_pictures(source)
    lacking = [name for name in QR_CODES if name not in named]
    if lacking:
        raise ValueError(f"{source} lacks the QR code picture(s) named {', '.join(lacking)}")
    return {named[name]: qr_picture(addresses(talk, lang)[key]) for name, key in QR_CODES.items()}


def build(talk, lang, out):
    talk, out = Path(talk), Path(out)
    source = talk / "deck.pptx"
    deck = out / f"{talk.name}.pptx"
    printed = {name: addresses(talk, lang)[key] for name, key in PRINTED_ADDRESSES.items()}
    if lang == "en":
        translations, pictures = None, qr_codes(talk, lang)
    else:
        translations = json.loads((talk / "translations" / lang / "deck.json").read_text())
        missing = [
            (location, text)
            for location, text, context in deck_text.read_runs(source)
            if deck_text.lookup(translations, text, context) is None
        ]
        if missing:
            raise MissingTranslations(talk, lang, missing)
        pictures = replacement_pictures(talk, lang) | qr_codes(talk, lang)
    out.mkdir(parents=True, exist_ok=True)
    found = set()

    def rewrite(location, root):
        if translations is not None:
            for t, context in deck_text.runs(root):
                t.text = deck_text.lookup(translations, t.text, context)
        found.update(deck_text.set_named_text(root, printed))

    deck_text.write_deck(source, deck, rewrite, pictures)
    if found != printed.keys():
        deck.unlink()
        raise ValueError(f"{source} lacks the text box(es) named {', '.join(sorted(printed.keys() - found))}")
    return deck


def fingerprint(talk, lang):
    """A hash of every source a language's Deck is built from.

    The English Deck source, the addresses its QR codes open, and for other
    languages the translation file and replacement pictures. Bump
    FINGERPRINT_VERSION when the build itself changes what it makes.
    """
    talk = Path(talk)
    sources = [("version", FINGERPRINT_VERSION.encode()),
               ("deck.pptx", (talk / "deck.pptx").read_bytes())]
    sources += [(key, addresses(talk, lang)[key].encode()) for key in QR_CODES.values()]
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
    built Deck and whose GhosType and Walkthrough links from addresses.json.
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
    links = addresses(talk, lang)
    page.render(talk, lang, out, {
        "address": links["attendee page"],
        "languages": attendee_page_links(talk, lang),
        "steps": page.steps(deck),
        "exercise": instructions,
        "exercise_prompt": exercise_prompt,
        "ghostype": links["ghostype"],
        "walkthrough": links["walkthrough"],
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
