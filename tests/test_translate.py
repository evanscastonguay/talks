"""The translation process, tested through its documented command."""
import json
import subprocess
import sys

import pytest
from conftest import ROOT, deck_text
from test_build_deck import edit_english

import build


def translate(*args):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "translate.py"), *map(str, args)],
        capture_output=True, text=True,
    )


def test_lists_missing_and_stale_strings_then_lets_an_agent_fill_them_in(talk, tmp_path):
    edit_english(talk, "AI does not always learn", "AI does not always learn from data")
    file = talk / "translations" / "fr" / "deck.json"

    result = translate(talk, "fr")

    assert result.returncode == 0, result.stderr
    assert "AI does not always learn from data" in result.stdout  # missing, with its place
    assert "slide 7" in result.stdout
    assert "AI does not always learn" in result.stdout.replace("AI does not always learn from data", "")  # stale
    assert "L’IA n’apprend pas toujours" in result.stdout  # its old French, as a hint
    entries = json.loads(file.read_text())
    assert entries["AI does not always learn from data"] is None
    assert "AI does not always learn" not in entries

    # The agent fills in the empty value; the build then uses it.
    entries["AI does not always learn from data"] = "L’IA n’apprend pas toujours des données"
    file.write_text(json.dumps(entries, ensure_ascii=False))
    out = build.build(talk, "fr", tmp_path / "out")
    assert deck_text(out)[6]["slide"][0] == "L’IA n’apprend pas toujours des données"


def test_check_fails_on_an_empty_value_and_changes_nothing(talk):
    edit_english(talk, "AI does not always learn", "AI does not always learn from data")
    translate(talk, "fr")
    file = talk / "translations" / "fr" / "deck.json"
    before = file.read_text()

    result = translate("--check", talk, "fr")

    assert result.returncode == 1
    assert "AI does not always learn from data" in result.stdout
    assert file.read_text() == before


def test_check_passes_on_a_complete_translation(talk):
    result = translate("--check", talk, "fr")

    assert result.returncode == 0, result.stdout


COMMITTED = [
    (lang.parent.parent.name, lang.name)
    for lang in sorted((ROOT / "talks").glob("*/translations/*"))
]


def test_there_is_at_least_one_committed_translation():
    assert ("solving-problems-with-an-ai-agent", "fr") in COMMITTED


@pytest.mark.parametrize("talk_name,lang", COMMITTED)
def test_every_committed_translation_is_up_to_date(talk_name, lang):
    """The gate a pull request meets: no missing or stale string in any language."""
    result = translate("--check", ROOT / "talks" / talk_name, lang)

    assert result.returncode == 0, result.stdout
