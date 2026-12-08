"""The Attendee page each language's output folder gets, read from the built files."""
import html
import json
import re
import shutil
from html.parser import HTMLParser

import pytest
from conftest import ROOT, deck_text
from test_build_qr import GHOSTYPE, WALKTHROUGHS

import build
import page as page_module

TALK = ROOT / "talks" / "solving-problems-with-an-ai-agent"
LANGUAGES = ["en", "fr"]
# The Triggers of GhosType's Default quickprompts, one per step, in step order
# (ghostype-chrome src/templates/default-quickprompts.json). Every install has them.
DEFAULT_TRIGGERS = ["/s1-explore", "/s2-clarify", "/s3-define", "/s4-solutions", "/s5-plan", "/s6-implement"]

# The six prompts of the French deck as presented on 2026-12-01 (slides 21, 23 and 24).
PRESENTED_FR_PROMPTS = [
    "Décris ce que contient ce fichier avant de calculer quoi que ce soit.",
    "Avant de commencer, pose-moi jusqu’à 5 questions à choix multiples.",
    "Reformule le problème en une phrase, les contraintes, les critères de réussite.",
    "Propose trois approches, avantages et inconvénients ; recommande la plus simple.",
    "Écris le plan dans un document : étapes, vérifications, arrêts pour décision.",
    "Pour chaque chiffre : source et calcul. Termine par ce dont tu doutes.",
]


class Page(HTMLParser):
    """The parts of a built page the tests read: texts by id, copy buttons, links, visible text."""

    def __init__(self, html):
        super().__init__()
        self.lang = None
        self.by_id, self.copy_buttons, self.links = {}, [], []
        self._data = []
        self._open = []  # elements with an id being read
        self._skip = 0
        self.feed(html)
        # The visible text, whitespace collapsed.
        self.text = " ".join("".join(self._data).split())

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "html":
            self.lang = attrs.get("lang")
        if tag in ("script", "style"):
            self._skip += 1
        if tag == "button" and "data-copy" in attrs:
            self.copy_buttons.append(attrs["data-copy"])
        for name in ("href", "src"):
            if name in attrs:
                self.links.append(attrs[name])
        if "id" in attrs:
            self.by_id[attrs["id"]] = ""
            self._open.append((tag, attrs["id"]))

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip -= 1
        if self._open and self._open[-1][0] == tag:
            self._open.pop()

    def handle_data(self, data):
        if self._skip:
            return
        for _, ident in self._open:
            self.by_id[ident] += data
        self._data.append(data)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Every language's output folder, built once."""
    root = tmp_path_factory.mktemp("built")
    return {lang: build.build_outputs(TALK, lang, root / lang) for lang in LANGUAGES}


def page(built, lang):
    return Page((built[lang] / "index.html").read_text())


def prompts(p):
    """The page's step prompts, in step order: what each step's copy button copies."""
    return [p.by_id[f"prompt-{n}"] for n in range(1, 7)]


def quoted_paragraphs(slides):
    """Every slide paragraph in quotes, without them."""
    marks = " \u00a0\u202f“”«»"
    return [text.strip(marks) for slide in slides for text in slide["slide"]
            if text.strip()[:1] in "“«" and text.strip()[-1:] in "”»"]


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_six_prompts_are_the_step_slides_prompts(built, lang):
    slides = deck_text(built[lang] / f"{TALK.name}.pptx")

    on_page = prompts(page(built, lang))

    assert len(on_page) == 6
    quoted = quoted_paragraphs(slides)
    assert all(prompt in quoted for prompt in on_page)
    assert [quoted.index(prompt) for prompt in on_page] == sorted(quoted.index(prompt) for prompt in on_page)


# The step names of each language's Deck (slides 21, 23 and 24).
DECK_STEP_NAMES = {
    "en": ["Explore", "Clarify", "Define", "Compare", "Plan", "Implement and verify"],
    "fr": ["Explorer", "Clarifier", "Définir", "Comparer", "Planifier", "Mettre en œuvre et vérifier"],
}


@pytest.mark.parametrize("lang", LANGUAGES)
def test_every_step_the_page_names_has_its_decks_name(built, lang):
    raw = (built[lang] / "index.html").read_text()
    named = re.findall(r">([1-6]) · ([^<]+)<", raw)

    assert len(named) == 18  # the prompts, the shortcuts and the six steps of the skills
    for number, name in named:
        assert html.unescape(name) == DECK_STEP_NAMES[lang][int(number) - 1], f"step {number}"


def test_the_french_page_has_the_french_decks_exact_prompts(built):
    assert prompts(page(built, "fr")) == PRESENTED_FR_PROMPTS


# The in-room exercise of the French deck as presented (slide 22).
PRESENTED_FR_EXERCISE = [
    "Écrivez une demande faite à l’IA cette semaine.",
    "Ajoutez : le but · une contrainte · un critère de réussite.",
    "Terminez par :",
]
PRESENTED_FR_EXERCISE_PROMPT = "Avant de commencer, quelles questions dois-tu me poser ?"


def exercise(p):
    return [p.by_id[f"exercise-{n}"] for n in range(1, 4)], p.by_id["exercise-prompt"]


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_exercise_is_the_exercise_slide(built, lang):
    slides = deck_text(built[lang] / f"{TALK.name}.pptx")
    p = page(built, lang)

    instructions, prompt = exercise(p)

    paragraphs = [text for slide in slides for text in slide["slide"]]
    assert [f"{n}. {line}" in paragraphs for n, line in enumerate(instructions, 1)] == [True] * 3
    assert prompt in quoted_paragraphs(slides)
    # The template to copy ends with the slide's closing question.
    assert "exercise-template" in p.copy_buttons
    assert p.by_id["exercise-template"].rstrip().endswith(prompt)


def test_the_french_exercise_has_the_french_decks_exact_wording(built):
    assert exercise(page(built, "fr")) == (PRESENTED_FR_EXERCISE, PRESENTED_FR_EXERCISE_PROMPT)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_ghostype_installs_from_the_listing_with_its_default_quickprompt_per_step(built, lang):
    p = page(built, lang)

    assert GHOSTYPE in p.links
    assert [p.by_id[f"shortcut-{n}"] for n in range(1, 7)] == DEFAULT_TRIGGERS


@pytest.mark.parametrize("lang", LANGUAGES)
def test_ghostype_needs_no_setup_three_steps_ending_with_s2_clarify(built, lang):
    p = page(built, lang)

    steps = [p.by_id[f"ghostype-step-{n}"] for n in range(1, 4)]

    assert "ghostype-step-4" not in p.by_id
    assert "/s2-clarify" in steps[2]
    # Nothing to add by hand: the six quickprompts come with the extension.
    assert "quickprompt" not in p.by_id["ghostype"].lower()


@pytest.mark.parametrize("lang", LANGUAGES)
def test_ghostype_links_to_the_walkthrough_in_the_pages_language(built, lang):
    links = page(built, lang).links

    assert WALKTHROUGHS[lang] in links
    assert all(other not in links for code, other in WALKTHROUGHS.items() if code != lang)


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_slides_are_linked_to_view_and_download(built, lang):
    p = page(built, lang)

    for name in (f"{TALK.name}-web.pdf", f"{TALK.name}.pptx", f"{TALK.name}.pdf"):
        assert name in p.links
        assert (built[lang] / name).is_file()


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_slides_link_the_talks_releases_for_every_version_and_language(built, lang):
    assert "https://github.com/evanscastonguay/talks/releases" in page(built, lang).links


def test_each_page_links_to_the_other_language(built):
    assert page(built, "en").lang == "en" and page(built, "fr").lang == "fr"
    assert "../fr/" in page(built, "en").links
    assert "../en/" in page(built, "fr").links


def test_the_english_page_keeps_the_landing_content(built):
    p = page(built, "en")
    text = p.text

    assert "claude plugin install problem-solving --marketplace evanscastonguay/skills" in text
    assert "Go further: the full skills" in text
    for link in ("https://github.com/evanscastonguay/skills",
                 "https://github.com/evanscastonguay/skills#install",
                 "https://github.com/evanscastonguay/skills/issues"):
        assert link in p.links


@pytest.mark.parametrize("lang", LANGUAGES)
def test_the_full_skills_give_the_chatgpt_route(built, lang):
    p = page(built, lang)

    assert "https://github.com/evanscastonguay/skills/releases/latest" in p.links
    assert "ChatGPT" in p.text


def test_the_french_page_has_no_english_template_text_left(built):
    """Every string of the template reached the French page translated, except names and code."""
    english = set(page_module.page_strings((TALK / "page.html").read_text()))
    same_in_french = {key for key, value in page_module.translations(TALK, "fr").items() if key == value}

    french = page(built, "fr").text

    def shown(key):
        """The words of a template string as a browser shows them."""
        return " ".join(html.unescape(re.sub("<[^>]+>", "", key)).split())

    left = [key for key in english - same_in_french
            if re.search(rf"(?<!\w){re.escape(shown(key))}(?!\w)", french)]

    assert left == []
    # No page string is left in English.
    assert same_in_french == set()


def test_a_changed_page_string_stops_the_french_build_and_is_named(tmp_path):
    talk = shutil.copytree(TALK, tmp_path / TALK.name)
    template = talk / "page.html"
    template.write_text(template.read_text().replace('_("Copy")', '_("Copy the prompt")'))

    with pytest.raises(page_module.MissingPageTranslations) as error:
        build.build_outputs(talk, "fr", tmp_path / "fr")

    assert "Copy the prompt" in str(error.value)
    assert not (tmp_path / "fr").exists()
    # English needs no translation file.
    assert (build.build_outputs(talk, "en", tmp_path / "en") / "index.html").is_file()


def test_the_ghostype_install_link_comes_from_the_addresses_file(tmp_path):
    talk = shutil.copytree(TALK, tmp_path / TALK.name)
    addresses = json.loads((talk / "addresses.json").read_text())
    addresses["fr"]["ghostype"] = "https://example.org/ghostype-fr"
    (talk / "addresses.json").write_text(json.dumps(addresses))

    out = build.build_outputs(talk, "fr", tmp_path / "fr")

    links = Page((out / "index.html").read_text()).links
    assert "https://example.org/ghostype-fr" in links
    assert GHOSTYPE not in links


def test_the_walkthrough_link_comes_from_the_addresses_file(tmp_path):
    talk = shutil.copytree(TALK, tmp_path / TALK.name)
    addresses = json.loads((talk / "addresses.json").read_text())
    addresses["fr"]["walkthrough"] = "https://example.org/walkthrough-fr"
    (talk / "addresses.json").write_text(json.dumps(addresses))
    # The Walkthrough address is a PDF source (its QR code): stand in for the re-export.
    build.record_fingerprint(build.pdf_path(talk, "fr"), build.fingerprint(talk, "fr"))

    out = build.build_outputs(talk, "fr", tmp_path / "fr")

    links = Page((out / "index.html").read_text()).links
    assert "https://example.org/walkthrough-fr" in links
    assert WALKTHROUGHS["fr"] not in links


@pytest.mark.parametrize("lang", LANGUAGES)
def test_visitors_can_find_the_speaker_on_linkedin_near_the_introduction(built, lang):
    raw = (built[lang] / "index.html").read_text()
    introduction = raw.split('<h2 id="prompts">')[0]

    assert '<a href="https://www.linkedin.com/in/castonguay-evans-a1a2b6/">Evans Castonguay</a>' in introduction


@pytest.mark.parametrize(("lang", "invitation"), [
    ("en", "Follow Evans on LinkedIn for practical ways to work with AI."),
    ("fr", "Suivez Evans sur LinkedIn pour découvrir des façons concrètes de travailler avec l’IA."),
])
def test_visitors_can_follow_evans_after_using_the_resources(built, lang, invitation):
    raw = (built[lang] / "index.html").read_text()
    after_resources = raw.split('href="https://github.com/evanscastonguay/skills"')[-1]
    closing = Page(after_resources)

    assert invitation in closing.text
    assert "https://www.linkedin.com/in/castonguay-evans-a1a2b6/" in closing.links


@pytest.mark.parametrize(("lang", "muse_setup", "claude_setup"), [
    ("en", "For muse.ai, enable the site in the extension popup under Settings → Sites.", "Sign in to use Claude."),
    ("fr", "Pour muse.ai, activez le site dans la fenêtre de l’extension, sous Settings → Sites.", "Connectez-vous pour utiliser Claude."),
])
def test_ghostype_explains_supported_sites_and_required_setup(built, lang, muse_setup, claude_setup):
    p = page(built, lang)
    setup = p.by_id["ghostype"]

    for site in ("ChatGPT", "Claude", "Gemini", "Grok", "muse.ai"):
        assert site in setup
    assert muse_setup in setup
    assert claude_setup in setup
    assert GHOSTYPE in p.links
