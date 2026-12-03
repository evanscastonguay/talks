# Translating a talk

English is the only language anyone edits. Each other language is built from the English sources plus one translation file per language, which an agent fills in and a person reviews. CI never translates and no paid translation service is used. Words are defined in [GLOSSARY.md](GLOSSARY.md).

## Where things are

| Path | What it is |
| --- | --- |
| `talks/<talk>/deck.pptx` | The English Deck source, slides and speaker notes |
| `talks/<talk>/translations/<language>/deck.json` | Its translation file for one language, for example `fr` |
| `talks/<talk>/page.html` | The English Attendee page template; each string to translate is written `_("English text")` |
| `talks/<talk>/translations/<language>/page.json` | The page's translation file for one language, in the same form as `deck.json` |
| `talks/<talk>/translations/<language>/pictures/<name>` | A replacement for one picture of the Deck source in that language (optional) |
| `talks/<talk>/addresses.json` | The languages of the talk and each one's addresses: its Attendee page, which the title slide's QR code opens, its Walkthrough, which the closing slide's QR code opens, and the GhosType listing, which the Attendee page links. The build makes both QR codes and prints their addresses; the Deck source holds only placeholders |
| `talks/<talk>/pdf/<language>/<talk>.pdf` | Each language's full PDF, exported by PowerPoint (see below) |

## Pictures with words in them

Labels belong in the slide's text boxes, over the picture, so they are translated with the text. When a picture itself has words in it, give it a replacement per language: save the translated picture as `translations/<language>/pictures/<name>`, where `<name>` is the picture's file name inside the PPTX (`ppt/media/image2.png`, for example; unzip the Deck source to see them). The build puts it in place of the English picture for that language only. A picture without a replacement stays the English one. The build fails and names any replacement whose picture the Deck source no longer has, for example after PowerPoint renumbered its pictures.

Today no language has a replacement, by decision: the pictures of slides 18 (the context bridge) and 19 (the smart intern) carry no words, and every label on them is slide text over the picture, translated with the rest of the slide. The replacement mechanism stays for a future picture whose words cannot be moved into text boxes.

## After changing the English Deck or the Attendee page

Run, for each language:

```sh
python scripts/translate.py talks/solving-problems-with-an-ai-agent fr
```

For the Deck (`deck.json`) and then the Attendee page (`page.json`), it prints the **missing** strings (new or changed English, each with its slide and paragraph, or `page`) and the **stale** ones (English that is gone, with its old translation as a hint). It writes each missing string into its translation file with the value `null` and removes the stale ones. Then hand it to an agent with this request:

> Fill in every `null` in `talks/solving-problems-with-an-ai-agent/translations/fr/deck.json` and `page.json` with its French translation. Use the output of `python scripts/translate.py` for each string's slide and paragraph, and reuse the wording of the stale translations it lists where the meaning is unchanged. Keep the tone, length and typography of the existing French entries, since each Deck string must fit the same box on the slide; keep the words the Deck uses (a prompt is a « demande »). Keep every HTML tag of a page string, translating only the words. Change nothing else, then run `python scripts/translate.py --check talks/solving-problems-with-an-ai-agent fr` and `python -m pytest`.

Review the diff of the translation files, then commit them with the English change. A new language starts the same way: the command creates the files with every string set to `null`. Add the language's name, written in that language, to `language_names` at the top of `page.html`, and its addresses to `addresses.json`.

## The Attendee page

`page.html` is a Jinja template. Only the strings written `_("...")` are translated. The six step names, their prompts and the exercise are not in it: the build takes them from the language's built Deck (the step slides and the exercise slide), so the page always has the slides' exact wording. The GhosType and Walkthrough links come from `addresses.json`. `python scripts/publish.py build <site>` builds every language at the folder of its Attendee page address, and `python scripts/publish.py check <site>` fails, listing them, on a missing output or a link to a file the site does not have.

## The translation file

Each key is the English text of one text run (a stretch of text with one format) and each value its translation:

```json
{
  "Rules": "Règles",
  "learning": {"Deep\nlearning": "profond", "Machine\nlearning": "automatique"}
}
```

When one English run needs different translations in different places, its value is an object keyed by the English paragraph that holds the run, with `\n` for a line break; list every paragraph the run appears in. Keys stay sorted, so a change is a small diff.

The first French `deck.json` was made once, when the English Deck source was written from the French deck presented on 2026-12-01: a one-off script paired each English run with the French run in the same place. It is no longer in the repository, since nothing uses it; every change since goes through `translate.py` and an agent as above.

## The PDFs

PowerPoint, the app the Deck is made in, makes each language's full PDF. GitHub's runners have no PowerPoint, so after any change to a talk's sources (English Deck, translation file, pictures, or the Attendee page or Walkthrough address), run this on a Mac with Microsoft PowerPoint, then commit the PDFs it writes:

```sh
python scripts/export-pdfs.py talks/solving-problems-with-an-ai-agent
```

For each language it builds the PPTX, has PowerPoint save it as PDF and writes `talks/<talk>/pdf/<language>/<talk>.pdf`, recording a fingerprint of the sources in the PDF. It opens and closes only its own copies and never quits PowerPoint; if PowerPoint does not answer for 60 seconds (a dialog left open in it blocks it), it stops and says so. Add language codes after the talk to export only those. CI checks each committed PDF's fingerprint against the current sources and builds the light PDF from it.

The fingerprint also holds `FINGERPRINT_VERSION`, at the top of `scripts/build.py`. Bump it in any change to how the PPTX is built (`build.py`, `deck_text.py`, the QR code style), even when the sources stay the same: every committed PDF then goes stale, and CI asks for this export until they are made again. A change that leaves every built PPTX byte for byte the same needs no bump.

## Checks

- `python scripts/translate.py --check <talk> <language>` changes nothing and exits 1 if any string of the Deck or the Attendee page is missing or stale.
- `python scripts/build.py <talk> <language> <out>` fails and names each English string a translation file lacks. It also fails, naming the export command, when a committed PDF was not exported from the current sources. `all` instead of a language builds every language into `<out>/<language>/`.
- The tests run these checks on every pull request (`.github/workflows/tests.yml`) and upload every language's output folder as the `decks` artifact. `python -m pytest -m powerpoint` runs the export command's own test, on a Mac with PowerPoint only.
- The Pages workflow (`.github/workflows/pages.yml`) builds every language and runs `python scripts/publish.py check` before and after Jekyll, and `python scripts/check_links.py <site>`, which fails on a link from the pages to another site that is not live; pull requests build without deploying.
