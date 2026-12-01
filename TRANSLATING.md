# Translating a talk

English is the only language anyone edits. Each other language is built from the English sources plus one translation file per language, which an agent fills in and a person reviews. CI never translates and no paid translation service is used. Words are defined in [GLOSSARY.md](GLOSSARY.md).

## Where things are

| Path | What it is |
| --- | --- |
| `talks/<talk>/deck.pptx` | The English Deck source, slides and speaker notes |
| `talks/<talk>/translations/<language>/deck.json` | Its translation file for one language, for example `fr` |
| `talks/<talk>/translations/<language>/pictures/<name>` | A replacement for one picture of the Deck source in that language (optional) |

## Pictures with words in them

Labels belong in the slide's text boxes, over the picture, so they are translated with the text. When a picture itself has words in it, give it a replacement per language: save the translated picture as `translations/<language>/pictures/<name>`, where `<name>` is the picture's file name inside the PPTX (`ppt/media/image2.png`, for example; unzip the Deck source to see them). The build puts it in place of the English picture for that language only. A picture without a replacement stays the English one. The build fails and names any replacement whose picture the Deck source no longer has, for example after PowerPoint renumbered its pictures.

## After changing the English Deck

Run, for each language:

```sh
python scripts/translate.py talks/solving-problems-with-an-ai-agent fr
```

It prints the **missing** strings (new or changed English, each with its slide and paragraph) and the **stale** ones (English that is gone, with its old translation as a hint). It writes each missing string into the translation file with the value `null` and removes the stale ones. Then hand it to an agent with this request:

> Fill in every `null` in `talks/solving-problems-with-an-ai-agent/translations/fr/deck.json` with its French translation. Use the output of `python scripts/translate.py` for each string's slide and paragraph, and reuse the wording of the stale translations it lists where the meaning is unchanged. Keep the tone, length and typography of the existing French entries, since each string must fit the same box on the slide. Change nothing else, then run `python scripts/translate.py --check talks/solving-problems-with-an-ai-agent fr` and `python -m pytest`.

Review the diff of the translation file, then commit it with the English change. A new language starts the same way: the command creates the file with every string set to `null`.

## The translation file

Each key is the English text of one text run (a stretch of text with one format) and each value its translation:

```json
{
  "Rules": "Règles",
  "learning": {"Deep\nlearning": "profond", "Machine\nlearning": "automatique"}
}
```

When one English run needs different translations in different places, its value is an object keyed by the English paragraph that holds the run, with `\n` for a line break; list every paragraph the run appears in. Keys stay sorted, so a change is a small diff.

## Checks

- `python scripts/translate.py --check <talk> <language>` changes nothing and exits 1 if any string is missing or stale.
- `python scripts/build.py <talk> <language> <out>` fails and names each English string the translation file lacks.
- The tests run both checks on every pull request (`.github/workflows/tests.yml`).
