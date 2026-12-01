"""Builds one language of a talk from its English sources.

Usage: python scripts/build.py <talk folder> <language> <output folder>
Example: python scripts/build.py talks/solving-problems-with-an-ai-agent fr dist/fr

The talk folder holds the English Deck source (deck.pptx) and one translation
file per language (translations/<language>/deck.json). The output folder gets
<talk>.pptx: the English source as is for "en", otherwise the source with
every text run translated and every format property kept.

A picture with words in it may have a replacement in one language:
translations/<language>/pictures/<name> replaces the Deck source's picture of
that name (its file name in the PPTX's ppt/media folder, for example
image2.png). A picture without a replacement stays the English one.

Fails, naming each English string, when the translation file lacks one, and
naming each replacement for a picture the Deck source does not have.
"""
import json
import shutil
import sys
from pathlib import Path

import deck_text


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


def replacement_pictures(talk, lang):
    """{picture name: bytes} for one language, from translations/<language>/pictures/."""
    folder = talk / "translations" / lang / "pictures"
    if not folder.is_dir():
        return {}
    replacements = {
        f.name: f.read_bytes() for f in sorted(folder.iterdir()) if not f.name.startswith(".")
    }
    known = deck_text.pictures(talk / "deck.pptx")
    unknown = [name for name in replacements if name not in known]
    if unknown:
        raise UnknownPictures(folder, unknown, known)
    return replacements


def build(talk, lang, out):
    talk, out = Path(talk), Path(out)
    source = talk / "deck.pptx"
    deck = out / f"{talk.name}.pptx"
    if lang == "en":
        out.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, deck)
        return deck
    translations = json.loads((talk / "translations" / lang / "deck.json").read_text())
    missing = [
        (location, text)
        for location, text, context in deck_text.read_runs(source)
        if deck_text.lookup(translations, text, context) is None
    ]
    if missing:
        raise MissingTranslations(talk, lang, missing)
    pictures = replacement_pictures(talk, lang)
    out.mkdir(parents=True, exist_ok=True)

    def translate(location, root):
        for t, context in deck_text.runs(root):
            t.text = deck_text.lookup(translations, t.text, context)

    deck_text.write_deck(source, deck, translate, pictures)
    return deck


def main():
    talk, lang, out = sys.argv[1:4]
    try:
        print(build(talk, lang, out))
    except (MissingTranslations, UnknownPictures) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
