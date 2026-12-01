"""Compare two slide PDFs page by page and report how much each page differs.

Both PDFs are rendered at the same size (WIDTH pixels wide, in grey) and
compared pixel by pixel, with a tolerance for small shifts: a pixel of one
page counts as different only if no pixel within SHIFT pixels of it on the
other page comes within LEVEL grey levels (out of 255), checked both ways.
A page's score is the percentage of its pixels that differ: 0 for identical
pages and for text moved by a few pixels; a missing or substituted word
scores in proportion to its ink.

Writes into <outdir>:
  report.json         {"threshold", "pages": [{"page", "score", "image", "fonts"}], "failing"}
                      fonts: the fonts the candidate page draws text with, to spot
                      substituted fonts
  report.md           the same as a table, worst pages first
  pages/page-NN.png   reference | candidate | difference (red), side by side
  contact-sheet.png   every page's triple as thumbnails, with its score

With --threshold T, exits 1 and names each page scoring above T.
Exits 2 if the PDFs have different page counts.

Usage: python scripts/compare-pdfs.py <reference.pdf> <candidate.pdf> <outdir> [--threshold T]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pymupdf
from PIL import Image, ImageDraw, ImageFilter

WIDTH = 1376
LEVEL = 48
SHIFT = 3
THUMB = 360


def fonts(page):
    """Font names used on the page, without the subset prefix (ABCDEF+Arial-BoldMT)."""
    return sorted({f[3].split("+", 1)[-1] for f in page.get_fonts()})


def render(page):
    zoom = WIDTH / page.rect.width
    pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), colorspace=pymupdf.csRGB, alpha=False)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def unmatched(a, b):
    """Pixels of a with no pixel of b within SHIFT pixels at a grey level within LEVEL."""
    size = 2 * SHIFT + 1
    lo = np.asarray(b.filter(ImageFilter.MinFilter(size)), dtype=np.int16)
    hi = np.asarray(b.filter(ImageFilter.MaxFilter(size)), dtype=np.int16)
    a = np.asarray(a, dtype=np.int16)
    return (a < lo - LEVEL) | (a > hi + LEVEL)


def score(ref, cand):
    """Percentage of pixels that differ (see the module comment), and the mask of those pixels."""
    r, c = ref.convert("L"), cand.resize(ref.size).convert("L")
    mask = unmatched(r, c) | unmatched(c, r)
    return round(100 * float(mask.mean()), 3), mask


def diff_image(ref, mask):
    faded = Image.blend(ref.convert("L").convert("RGB"), Image.new("RGB", ref.size, "white"), 0.7)
    red = Image.new("RGB", ref.size, (220, 0, 0))
    return Image.composite(red, faded, Image.fromarray(mask.astype(np.uint8) * 255))


def side_by_side(images):
    w, h = images[0].size
    out = Image.new("RGB", (w * len(images), h), "white")
    for i, img in enumerate(images):
        out.paste(img.resize((w, h)), (i * w, 0))
    return out


def contact_sheet(triples, labels):
    th = round(THUMB * triples[0].height / triples[0].width * 3)
    row_h = th + 28
    sheet = Image.new("RGB", (THUMB * 3, row_h * len(triples)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (triple, label) in enumerate(zip(triples, labels)):
        sheet.paste(triple.resize((THUMB * 3, th)), (0, i * row_h + 24))
        draw.text((6, i * row_h + 6), label, fill="black")
    return sheet


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("reference")
    ap.add_argument("candidate")
    ap.add_argument("outdir")
    ap.add_argument("--threshold", type=float)
    args = ap.parse_args()

    ref_doc, cand_doc = pymupdf.open(args.reference), pymupdf.open(args.candidate)
    if len(ref_doc) != len(cand_doc):
        print(f"{args.reference} has {len(ref_doc)} pages, "
              f"{args.candidate} has {len(cand_doc)} pages", file=sys.stderr)
        return 2

    out = Path(args.outdir)
    (out / "pages").mkdir(parents=True, exist_ok=True)
    pages, triples = [], []
    for n, (rp, cp) in enumerate(zip(ref_doc, cand_doc), start=1):
        ref, cand = render(rp), render(cp)
        s, mask = score(ref, cand)
        triple = side_by_side([ref, cand.resize(ref.size), diff_image(ref, mask)])
        image = f"pages/page-{n:02d}.png"
        triple.save(out / image)
        triples.append(triple.resize((triple.width // 2, triple.height // 2)))
        pages.append({"page": n, "score": s, "image": image, "fonts": fonts(cp)})

    failing = [p["page"] for p in pages if args.threshold is not None and p["score"] > args.threshold]
    contact_sheet(triples, [f"page {p['page']}: {p['score']}" for p in pages]).save(out / "contact-sheet.png")
    (out / "report.json").write_text(json.dumps(
        {"threshold": args.threshold, "pages": pages, "failing": failing}, indent=2) + "\n")

    rows = sorted(pages, key=lambda p: -p["score"])
    md = ["| Page | Score (% of pixels) | Side by side | Candidate fonts |", "| ---: | ---: | --- | --- |"]
    md += [f"| {p['page']} | {p['score']} | [{p['image']}]({p['image']}) | {', '.join(p['fonts'])} |" for p in rows]
    head = f"Threshold: {args.threshold}. Failing pages: {failing or 'none'}.\n\n" if args.threshold is not None else ""
    (out / "report.md").write_text(head + "\n".join(md) + "\n")

    for p in rows:
        print(f"page {p['page']}: {p['score']}" + (" FAIL" if p["page"] in failing else ""))
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
