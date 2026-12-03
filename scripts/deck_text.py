"""Reads and rewrites the text runs of a Deck (PPTX), slides and speaker notes.

A text run is one <a:r> with its own formatting. Translation replaces the text
of each run and leaves every format property alone. Runs that hold only
whitespace are not translated.

A translation file maps English run text to translated text:

    {"Rules": "Règles",
     "AI": {"AI": "IA", "Generative\\nAI": "générative"}}

A plain string is used wherever that English run appears. An object is used
when one English run needs different translations in different places: its
keys are the English paragraphs that contain the run (line breaks as "\\n"),
and every paragraph the run appears in must be listed.
"""
import copy
import json
import posixpath
import zipfile
from pathlib import Path

from lxml import etree

DRAWINGML = "http://schemas.openxmlformats.org/drawingml/2006/main"
PRESENTATIONML = "http://schemas.openxmlformats.org/presentationml/2006/main"
RELATIONSHIPS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_RELATIONSHIPS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _rels(zf, part):
    folder, name = posixpath.split(part)
    rels_part = f"{folder}/_rels/{name}.rels"
    out = {}
    if rels_part in zf.namelist():
        for rel in etree.fromstring(zf.read(rels_part)).iter(f"{{{PACKAGE_RELATIONSHIPS}}}Relationship"):
            target = posixpath.normpath(posixpath.join(folder, rel.get("Target")))
            out[rel.get("Id")] = (rel.get("Type").rsplit("/", 1)[-1], target)
    return out


def text_parts(zf):
    """Yield (location, part name) for each slide, then its notes, in show order."""
    pres = etree.fromstring(zf.read("ppt/presentation.xml"))
    pres_rels = _rels(zf, "ppt/presentation.xml")
    for number, sld in enumerate(pres.iter(f"{{{PRESENTATIONML}}}sldId"), 1):
        slide = pres_rels[sld.get(f"{{{RELATIONSHIPS}}}id")][1]
        yield f"slide {number}", slide
        for kind, target in _rels(zf, slide).values():
            if kind == "notesSlide":
                yield f"slide {number} notes", target


def paragraph_text(p):
    """The text of an <a:p>, with "\\n" for each line break."""
    out = []
    for child in p:
        name = etree.QName(child).localname
        if name == "br":
            out.append("\n")
        elif name in ("r", "fld"):
            t = child.find(f"{{{DRAWINGML}}}t")
            out.append(t.text or "" if t is not None else "")
    return "".join(out)


def runs(root):
    """Yield (<a:t> element, paragraph text) for each translatable run."""
    for p in root.iter(f"{{{DRAWINGML}}}p"):
        context = None
        for r in p.iterchildren(f"{{{DRAWINGML}}}r"):
            t = r.find(f"{{{DRAWINGML}}}t")
            if t is None or not (t.text or "").strip():
                continue
            if context is None:
                context = paragraph_text(p)
            yield t, context


def read_runs(path):
    """Yield (location, English text, paragraph text) for every translatable run."""
    with zipfile.ZipFile(path) as zf:
        for location, part in text_parts(zf):
            for t, context in runs(etree.fromstring(zf.read(part))):
                yield location, t.text, context


def lookup(translations, text, context):
    """The translation of one run, or None when the file lacks it."""
    entry = translations.get(text)
    if isinstance(entry, dict):
        entry = entry.get(context)
    return entry if isinstance(entry, str) else None


def needed_keys(path):
    """The keys a translation file needs for this deck: {text: set of contexts}."""
    keys = {}
    for _, text, context in read_runs(path):
        keys.setdefault(text, set()).add(context)
    return keys


def pictures(path):
    """The names of a deck's pictures, as in its ppt/media folder (for example image2.png)."""
    with zipfile.ZipFile(path) as zf:
        return {Path(n).name for n in zf.namelist() if n.startswith("ppt/media/")}


def named_pictures(path):
    """{shape name: picture name} for every picture shape on the slides, the picture as in pictures()."""
    with zipfile.ZipFile(path) as zf:
        out = {}
        for location, part in text_parts(zf):
            if location.endswith("notes"):
                continue
            rels = _rels(zf, part)
            for pic in etree.fromstring(zf.read(part)).iter(f"{{{PRESENTATIONML}}}pic"):
                name = pic.find(f".//{{{PRESENTATIONML}}}cNvPr").get("name")
                blip = pic.find(f".//{{{DRAWINGML}}}blip")
                target = rels.get(blip.get(f"{{{RELATIONSHIPS}}}embed"), (None, None))[1] if blip is not None else None
                if target and target.startswith("ppt/media/"):
                    out[name] = Path(target).name
        return out


def set_named_text(root, texts):
    """Write texts[shape name] as the only run of the first paragraph of each named text box in root.

    The run takes the paragraph's end-of-paragraph format, so an empty text
    box in the Deck source sets how the text looks. Returns the names found.
    """
    found = set()
    for sp in root.iter(f"{{{PRESENTATIONML}}}sp"):
        name = sp.find(f".//{{{PRESENTATIONML}}}cNvPr").get("name")
        p = sp.find(f".//{{{DRAWINGML}}}p")
        if name not in texts or p is None:
            continue
        end = p.find(f"{{{DRAWINGML}}}endParaRPr")
        for child in list(p):
            if etree.QName(child).localname in ("r", "br", "fld"):
                p.remove(child)
        r = etree.Element(f"{{{DRAWINGML}}}r")
        rpr = etree.SubElement(r, f"{{{DRAWINGML}}}rPr")
        if end is not None:
            rpr.attrib.update(end.attrib)
            rpr.extend(copy.deepcopy(child) for child in end)
        etree.SubElement(r, f"{{{DRAWINGML}}}t").text = texts[name]
        if end is not None:
            end.addprevious(r)
        else:
            p.append(r)
        found.add(name)
    return found


def write_deck(src, dst, rewrite=None, pictures=None):
    """Copy a PPTX, passing each slide and notes part's XML root through rewrite(location, root).

    pictures maps a picture name (see pictures()) to the bytes that replace it.
    Without rewrite, every part but those pictures is copied byte for byte.
    """
    pictures = pictures or {}
    with zipfile.ZipFile(src) as zin:
        parts = dict((part, location) for location, part in text_parts(zin)) if rewrite else {}
        with zipfile.ZipFile(dst, "w") as zout:
            for info in zin.infolist():
                data = zin.read(info)
                if info.filename in parts:
                    root = etree.fromstring(data)
                    rewrite(parts[info.filename], root)
                    data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                elif info.filename.startswith("ppt/media/") and Path(info.filename).name in pictures:
                    data = pictures[Path(info.filename).name]
                zout.writestr(info, data)


def read_translations(file):
    """A translation file's entries, or {} when the file does not exist yet."""
    file = Path(file)
    return json.loads(file.read_text()) if file.exists() else {}


def dump_translations(entries):
    """A translation file's text: sorted keys, so a change shows as a small diff."""
    return json.dumps(entries, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
