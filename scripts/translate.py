"""Brings a talk's translation files up to date with its English sources.

Usage:
  python scripts/translate.py <talk folder> <language>          update the files
  python scripts/translate.py --check <talk folder> <language>  report only

A talk has two English sources, each with one translation file per language:
the Deck source (deck.pptx, translated in translations/<language>/deck.json)
and the Attendee page template (page.html, translated in
translations/<language>/page.json). For each, lists the English strings the
translation file lacks (missing) and the ones the source no longer has
(stale). Without --check it writes each missing string into the file with a
null value for an agent to fill in, and removes the stale ones, printing
their old translation as a hint. A new language starts from empty files.
--check changes nothing and exits 1 if anything is missing or stale. Nothing
here calls a translation service; see TRANSLATING.md.
"""
import json
import sys
from pathlib import Path

import deck_text
import page


def status(talk, lang):
    """Return (entries, missing, stale) for a talk's translation file."""
    talk = Path(talk)
    file = talk / "translations" / lang / "deck.json"
    entries = json.loads(file.read_text()) if file.exists() else {}
    needed = deck_text.needed_keys(talk / "deck.pptx")
    missing, seen = [], set()
    for location, text, context in deck_text.read_runs(talk / "deck.pptx"):
        if deck_text.lookup(entries, text, context) is None and (text, context) not in seen:
            seen.add((text, context))
            missing.append((location, text, context))
    stale = []
    for text, value in entries.items():
        if text not in needed:
            stale.append((text, None, value))
        elif isinstance(value, dict):
            stale += [(text, c, v) for c, v in value.items() if c not in needed[text]]
    return entries, missing, stale


def page_status(talk, lang):
    """Return (entries, missing, stale) for a talk's Attendee page translation file."""
    talk = Path(talk)
    file = talk / "translations" / lang / "page.json"
    entries = json.loads(file.read_text()) if file.exists() else {}
    needed = page.page_strings((talk / "page.html").read_text())
    missing = [("page", text, text) for text in needed if not isinstance(entries.get(text), str)]
    stale = [(text, None, value) for text, value in entries.items() if text not in needed]
    return entries, missing, stale


def update(entries, missing, stale):
    for text, context, _ in stale:
        if context is None:
            del entries[text]
        else:
            del entries[text][context]
    for _, text, context in missing:
        if isinstance(entries.get(text), dict):
            entries[text][context] = None
        else:
            entries[text] = None
    return entries


def report(file, missing, stale):
    lines = [f"{file}: {len(missing)} missing, {len(stale)} stale."]
    if missing:
        lines.append("\nMissing: translate each English string; its value in the file is null.")
        for location, text, context in missing:
            lines.append(f"  {location}: {json.dumps(text, ensure_ascii=False)}")
            if context != text:
                lines.append(f"      in paragraph: {json.dumps(context, ensure_ascii=False)}")
    if stale:
        lines.append("\nStale: the Deck source no longer has these; their old translation, as a hint:")
        for text, context, value in stale:
            where = "" if context is None else f" in paragraph {json.dumps(context, ensure_ascii=False)}"
            lines.append(
                f"  {json.dumps(text, ensure_ascii=False)}{where} was {json.dumps(value, ensure_ascii=False)}"
            )
    return "\n".join(lines)


def main(argv):
    check = "--check" in argv
    talk, lang = [a for a in argv if a != "--check"]
    sources = [("deck.json", status)]
    if (Path(talk) / "page.html").exists():
        sources.append(("page.json", page_status))
    outdated = False
    for name, status_of in sources:
        file = Path(talk) / "translations" / lang / name
        entries, missing, stale = status_of(talk, lang)
        outdated = outdated or bool(missing or stale)
        print(report(file, missing, stale))
        if check:
            continue
        if stale:
            print("\nRemoved the stale strings from the file.")
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(deck_text.dump_translations(update(entries, missing, stale)))
        if missing:
            print(f"\nNext: replace every null in {file} with its translation, then run "
                  f"python scripts/translate.py --check {talk} {lang}")
        print()
    return 1 if check and outdated else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
