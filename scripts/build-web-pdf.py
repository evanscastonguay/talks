"""Build a lighter copy of a slide PDF for reading in a browser.

Each page of the exported deck is one lossless picture, which makes the PDF
heavy to open on a phone. This re-encodes every picture as JPEG, no wider
than MAX_WIDTH pixels (still sharp on a 1080p screen); page sizes and any
text drawn on top of the pictures are kept as is.

Usage: python scripts/build-web-pdf.py <in.pdf> <out.pdf> [quality]
"""
import io
import sys

import pymupdf
from PIL import Image

MAX_WIDTH = 1920
src, dst = sys.argv[1], sys.argv[2]
quality = int(sys.argv[3]) if len(sys.argv) > 3 else 80

doc = pymupdf.open(src)
done = set()
for page in doc:
    for info in page.get_images(full=True):
        xref = info[0]
        if xref in done:
            continue
        done.add(xref)
        pix = pymupdf.Pixmap(doc, xref)
        if pix.n - pix.alpha != 3 or pix.alpha:
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix) if pix.n - pix.alpha != 3 else pymupdf.Pixmap(pix, 0)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        if img.width > MAX_WIDTH:
            img = img.resize((MAX_WIDTH, round(img.height * MAX_WIDTH / img.width)), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=quality, optimize=True, progressive=True)
        page.replace_image(xref, stream=buf.getvalue())
doc.save(dst, garbage=4, deflate=True)
print(f"{dst}: {len(doc)} pages, {len(done)} images re-encoded at JPEG quality {quality}")
