"""Builds one language of a talk from its English sources.

Usage: python scripts/build.py <talk folder> <language> <output folder>
Example: python scripts/build.py talks/solving-problems-with-an-ai-agent fr dist/fr

The talk folder holds the English Deck source (deck.pptx) and one translation
file per language (translations/<language>/deck.json). The output folder gets
<talk>.pptx: the English source as is for "en", otherwise the source with
every text run translated and every format property kept.

Fails, naming each English string, when the translation file lacks one.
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
    out.mkdir(parents=True, exist_ok=True)

    def translate(location, root):
        for t, context in deck_text.runs(root):
            t.text = deck_text.lookup(translations, t.text, context)

    deck_text.write_deck(source, deck, translate)
    return deck


def main():
    talk, lang, out = sys.argv[1:4]
    try:
        print(build(talk, lang, out))
    except MissingTranslations as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
