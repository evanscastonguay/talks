"""The Deck build, tested at its entry point: talk folder + language -> output folder."""
import zipfile

import pytest
from conftest import PRESENTED_FR, deck_text
from pptx import Presentation
from test_build_qr import ATTENDEE_PAGES, WALKTHROUGHS

import build


def zip_parts(path):
    with zipfile.ZipFile(path) as zf:
        return {name: zf.read(name) for name in zf.namelist()}


def test_english_build_is_the_english_source_but_for_its_qr_codes_and_their_addresses(talk, tmp_path):
    out = build.build(talk, "en", tmp_path / "out")

    assert out.name == "talk.pptx"
    built, source = zip_parts(out), zip_parts(talk / "deck.pptx")
    assert built.keys() == source.keys()
    pictures = [name for name in built if name.startswith("ppt/media/") and built[name] != source[name]]
    assert len(pictures) == 2  # the Attendee page and Walkthrough QR codes
    addresses = {ATTENDEE_PAGES["en"], WALKTHROUGHS["en"]}
    printed = [[("" if p in addresses else p) for p in slide["slide"]] for slide in deck_text(out)]
    assert printed == [slide["slide"] for slide in deck_text(talk / "deck.pptx")]


def written(paragraphs):
    return [p for p in paragraphs if p]


def test_french_build_has_the_text_of_the_presented_french_deck_but_its_new_title_and_closing(talk, tmp_path):
    out = build.build(talk, "fr", tmp_path / "out")

    built, presented = deck_text(out), deck_text(PRESENTED_FR)
    assert len(built) == len(presented) == 32
    for number, (b, p) in enumerate(zip(built, presented), 1):
        if number != 32:
            assert b["notes"] == p["notes"], f"slide {number} notes"
        if number not in (1, 32):
            assert b["slide"] == p["slide"], f"slide {number}"
    # Title: the presented text, then the Attendee page QR code's caption and address.
    assert written(built[0]["slide"]) == written(presented[0]["slide"]) + [
        "Diapos et demandes", ATTENDEE_PAGES["fr"],
    ]
    # Closing: the presented closing line, the GhosType pitch, and the Walkthrough's address
    # in place of the labels of the two presented QR codes.
    assert written(built[-1]["slide"]) == [
        "Transmettez votre\x0bcompréhension.",
        "Obtenez des résultats.",
        "GhosType — extension Chrome gratuite.",
        "Les six étapes déjà intégrées : tapez /s2-clarify.",
        "Tous les forfaits ChatGPT, même gratuit.",
        WALKTHROUGHS["fr"],
        "Merci à C. Dufort, G. Ing, W. Bille, M.-M. Corrigan et G. Mathias",
        "Suivez Evans sur LinkedIn pour des façons concrètes de travailler avec l’IA.",
        "linkedin.com/in/castonguay-evans-a1a2b6/",
    ]
    # Its notes: the pitch and the live-demo script in place of the presented notes about
    # the two QR codes, then the presented thanks and conclusion.
    assert built[-1]["notes"] == presented[-1]["notes"][:1] + [
        "Les six étapes de ce soir sont déjà intégrées dans GhosType, une extension Chrome gratuite. "
        "Elle fonctionne avec tous les forfaits ChatGPT, même gratuit; les Skills de ChatGPT sont "
        "réservées aux forfaits Business, Enterprise, Healthcare et Edu.",
        "",
        "DÉMO EN DIRECT. Avant la présentation : Chrome avec GhosType installé, une nouvelle "
        "conversation ChatGPT et le PDF de cette présentation prêt à joindre.",
        "Joignez le PDF et tapez : « Réponds en français. Je veux une fiche synthèse de cette "
        "présentation. »",
        "/s1-explore, Entrée. Vous décidez : est-ce bien ce que vous vouliez dire? Confirmez ou corrigez.",
        "/s2-clarify. Répondez aux questions à choix multiples à voix haute, avec la salle. "
        "Vous décidez : chaque réponse est un choix que l’IA aurait fait en silence.",
        "/s3-define. Vous décidez : acceptez ou corrigez l’énoncé du problème.",
        "/s4-solutions. Vous décidez : prenez la solution recommandée ou choisissez-en une autre.",
        "/s5-plan. Vous décidez : approuvez le plan, ou modifiez-le d’abord.",
        "/s6-implement. Vous décidez : vérifiez les preuves et les doutes avant de vous fier au résultat.",
        "Si le réseau tombe, ouvrez docs.ghostype.ca/exemple : la même démarche, déjà faite.",
        "De retour à cette diapo : scannez le code QR. C’est gratuit, et les six étapes y sont déjà.",
    ] + presented[-1]["notes"][4:]


def edit_english(talk, old, new):
    """Change one run of the English Deck source, as the maintainer would in PowerPoint."""
    deck = Presentation(talk / "deck.pptx")
    for slide in deck.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                for p in shape.text_frame.paragraphs:
                    for r in p.runs:
                        if r.text == old:
                            r.text = new
    deck.save(talk / "deck.pptx")


def test_french_build_fails_and_names_a_changed_english_string(talk, tmp_path):
    edit_english(talk, "AI does not always learn", "AI does not always learn from data")

    with pytest.raises(build.MissingTranslations) as error:
        build.build(talk, "fr", tmp_path / "out")

    assert "AI does not always learn from data" in str(error.value)
    assert not (tmp_path / "out" / "talk.pptx").exists()


@pytest.mark.parametrize("lang, invitation", [
    ("en", "Follow Evans on LinkedIn for practical ways to work with AI."),
    ("fr", "Suivez Evans sur LinkedIn pour des façons concrètes de travailler avec l’IA."),
])
def test_closing_invites_readers_to_follow_evans_with_a_readable_clickable_profile(talk, tmp_path, lang, invitation):
    out = build.build(talk, lang, tmp_path / lang)

    closing = Presentation(out).slides[-1]
    text = "\n".join(shape.text for shape in closing.shapes if shape.has_text_frame)
    assert invitation in text
    assert "linkedin.com/in/castonguay-evans-a1a2b6/" in text
    linked_text = [
        run.text
        for shape in closing.shapes if shape.has_text_frame
        for paragraph in shape.text_frame.paragraphs for run in paragraph.runs
        if run.hyperlink.address == "https://www.linkedin.com/in/castonguay-evans-a1a2b6/"
    ]
    assert "Evans" in linked_text
    assert "linkedin.com/in/castonguay-evans-a1a2b6/" in linked_text
