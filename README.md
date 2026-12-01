# talks

Talks and training material by Evans Castonguay on solving problems with AI agents. The skills they teach live in [evanscastonguay/skills](https://github.com/evanscastonguay/skills).

## Contents

| Path | What it is |
| --- | --- |
| Attendee pages | The page each Deck's closing QR code opens: the six prompts, the in-room exercise, GhosType shortcuts, the slides and the full skills. [English](https://evanscastonguay.github.io/talks/en/), [French](https://evanscastonguay.github.io/talks/fr/); https://evanscastonguay.github.io/talks/ opens the English one. Built from `talks/<talk>/page.html` by `python scripts/publish.py build <site>` |
| [talk.md](talk.md) | "The Map: AI-Assisted Development", a 45-minute talk script with slide notes |
| [training/](training/) | Practice guides for steps 3 (define), 4 (solutions) and 5 (plan), with examples and exercises |
| [talks/](talks/) | English sources: each talk's Deck source (PPTX with speaker notes), its Attendee page template, its translation files, its Attendee page addresses and each language's full PDF (exported by PowerPoint with `python scripts/export-pdfs.py talks/<talk>`). Build a language with `python scripts/build.py talks/<talk> <language> <out>`; see [TRANSLATING.md](TRANSLATING.md) and [GLOSSARY.md](GLOSSARY.md) |
| [presentation/](presentation/) | « Résoudre des problèmes avec un agent IA », a French talk as PPTX (with speaker notes) and PDF: [view in the browser](https://evanscastonguay.github.io/talks/presentation/resoudre-des-problemes-avec-un-agent-ia-evans-castonguay-web.pdf), or download the [latest release](https://github.com/evanscastonguay/talks/releases/latest); see its [README](presentation/README.md) |

The training guides refer to `skills/<name>/SKILL.md`; those files are in [evanscastonguay/skills](https://github.com/evanscastonguay/skills).

## Tests

`pip install -r scripts/requirements.txt`, then `python -m pytest`. CI runs them on every pull request. `tests/fixtures/` keeps the French deck as presented on 2026-12-01, which the French build must match; it is never published.

## License

MIT, see [LICENSE](LICENSE).
