"""Builds a talk's Attendee page for one language.

The page template, talks/<talk>/page.html, is English. Each string to
translate is written _("English text") in it; the translation file
talks/<talk>/translations/<language>/page.json maps each such string to its
translation, in the same form as the Deck's deck.json. A string may hold
HTML (a link, <code>); its translation keeps the same tags.

The step prompts and the exercise come from that language's built Deck, so
the page always shows the slides' exact wording.
"""
import json
from pathlib import Path

import jinja2
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

import deck_text

QUOTES = " \u00a0\u202f“”«»\""
STEP_NUMBERS = {"1", "2", "3", "4", "5", "6"}


class MissingPageTranslations(Exception):
    def __init__(self, file, missing):
        lines = [f"  {json.dumps(text, ensure_ascii=False)}" for text in missing]
        super().__init__(
            f"{file} lacks {len(missing)} English string(s) of the Attendee page template:\n"
            + "\n".join(lines)
            + "\nFill them in with: python scripts/translate.py (see TRANSLATING.md)"
        )


def _texts(shapes):
    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _texts(shape.shapes)
        elif shape.has_text_frame and shape.text_frame.text.strip():
            yield shape.text_frame.text.replace("\x0b", " ").strip()


def slide_texts(pptx):
    """Each slide's non-empty text boxes, in shape order, line breaks as spaces."""
    return [list(_texts(slide.shapes)) for slide in Presentation(pptx).slides]


def _quoted(text):
    return text[:1] in "“«\"" and text[-1:] in "”»\""


def unquote(text):
    return text.strip(QUOTES)


def steps(pptx):
    """The six steps as (number, name, prompt), from the step slides.

    A step is a number from 1 to 6, then the step's name, then its prompt in
    quotes, in three consecutive text boxes.
    """
    found = {}
    for texts in slide_texts(pptx):
        for number, name, prompt in zip(texts, texts[1:], texts[2:]):
            if number in STEP_NUMBERS and not _quoted(name) and _quoted(prompt):
                found.setdefault(int(number), (int(number), name, unquote(prompt)))
    if sorted(found) != [1, 2, 3, 4, 5, 6]:
        raise ValueError(f"{pptx}: expected six step prompts on the step slides, found steps {sorted(found)}")
    return [found[n] for n in range(1, 7)]


def exercise(pptx):
    """The in-room exercise as (three instructions, closing prompt), from its slide.

    The exercise slide has three text boxes numbered "1. ", "2. " and "3. ",
    then the prompt to end the request with, in quotes.
    """
    for texts in slide_texts(pptx):
        for i in range(len(texts) - 3):
            lines, prompt = texts[i:i + 3], texts[i + 3]
            if all(line.startswith(f"{n}. ") for n, line in enumerate(lines, 1)) and _quoted(prompt):
                return [line[3:] for line in lines], unquote(prompt)
    raise ValueError(f"{pptx}: no exercise slide (three numbered lines, then a prompt in quotes)")


def page_strings(template):
    """The English strings of a page template, in order, each once."""
    env = jinja2.Environment(extensions=["jinja2.ext.i18n"])
    return list(dict.fromkeys(message for _, _, message in env.extract_translations(template)))


def translations(talk, lang):
    """{English: translation} for a language's page strings; English maps each to itself."""
    talk = Path(talk)
    keys = page_strings((talk / "page.html").read_text())
    if lang == "en":
        return {key: key for key in keys}
    file = talk / "translations" / lang / "page.json"
    entries = deck_text.read_translations(file)
    missing = [key for key in keys if not isinstance(entries.get(key), str)]
    if missing:
        raise MissingPageTranslations(file, missing)
    return entries


def render(talk, lang, out, context):
    """Write out/index.html, the Attendee page of one language."""
    talk, out = Path(talk), Path(out)
    strings = translations(talk, lang)
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(talk),
        autoescape=True,
        undefined=jinja2.StrictUndefined,
        extensions=["jinja2.ext.i18n"],
        keep_trailing_newline=True,
    )
    env.install_gettext_callables(lambda s: strings[s], lambda s, p, n: strings[s if n == 1 else p], newstyle=True)
    page = out / "index.html"
    page.write_text(env.get_template("page.html").render(lang=lang, **context))
    return page
