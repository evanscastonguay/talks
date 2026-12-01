"""Makes a translation file by pairing an English Deck with the same deck in another language.

Used once, to extract the first French translation file from the French deck
that was presented, so the French build keeps its wording exactly. Both decks
must have the same slides, paragraphs and runs; runs that differ only by
spell-check marks are merged first, since PowerPoint splits runs at them.

Usage: python scripts/pair_decks.py <english.pptx> <translated.pptx> <out.json>

An English run that pairs with two different translations is keyed by the
English paragraph that contains it (see deck_text.py). The script fails if
one paragraph would still need two translations.
"""
import copy
import sys
import tempfile
from pathlib import Path

from lxml import etree

import deck_text
from deck_text import A

# Attributes PowerPoint sets for spell checking and editing, not formatting.
NOT_FORMAT = ("err", "dirty", "smtClean")


def _format(r):
    rpr = r.find(f"{{{A}}}rPr")
    if rpr is None:
        return b""
    rpr = copy.deepcopy(rpr)
    for name in NOT_FORMAT:
        rpr.attrib.pop(name, None)
    return etree.tostring(rpr)


def merge_runs(root):
    """Merge neighbouring runs of each paragraph that share their formatting."""
    for p in root.iter(f"{{{A}}}p"):
        previous = None
        for child in list(p):
            if etree.QName(child).localname != "r":
                previous = None
                continue
            if previous is not None and _format(previous) == _format(child):
                t, extra = previous.find(f"{{{A}}}t"), child.find(f"{{{A}}}t")
                t.text = (t.text or "") + (extra.text or "")
                p.remove(child)
                continue
            previous = child
        for rpr in p.iter(f"{{{A}}}rPr"):
            for name in NOT_FORMAT:
                rpr.attrib.pop(name, None)


def normalize(src, dst):
    deck_text.write_deck(src, dst, lambda location, root: merge_runs(root))


def pair(english, translated):
    with tempfile.TemporaryDirectory() as tmp:
        en_path, tr_path = Path(tmp, "en.pptx"), Path(tmp, "tr.pptx")
        normalize(english, en_path)
        normalize(translated, tr_path)
        en_runs, tr_runs = list(deck_text.read_runs(en_path)), list(deck_text.read_runs(tr_path))
    if len(en_runs) != len(tr_runs):
        sys.exit(f"the decks differ: {len(en_runs)} English runs, {len(tr_runs)} translated runs")
    seen = {}
    for (en_loc, text, context), (tr_loc, value, _) in zip(en_runs, tr_runs):
        if en_loc != tr_loc:
            sys.exit(f"the decks differ at {en_loc} / {tr_loc}")
        seen.setdefault(text, {}).setdefault(context, set()).add(value)
    out = {}
    for text, by_context in seen.items():
        values = set().union(*by_context.values())
        if len(values) == 1:
            out[text] = values.pop()
            continue
        for context, vals in by_context.items():
            if len(vals) > 1:
                sys.exit(f"{text!r} needs {sorted(vals)} in the same paragraph {context!r}")
        out[text] = {context: vals.pop() for context, vals in sorted(by_context.items())}
    return out


def main():
    english, translated, out = sys.argv[1:4]
    Path(out).write_text(deck_text.dump_translations(pair(english, translated)))


if __name__ == "__main__":
    main()
