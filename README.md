# talks

Talks and training material by Evans Castonguay on solving problems with AI agents. The skills they teach live in [evanscastonguay/skills](https://github.com/evanscastonguay/skills).

## Contents

| Path | What it is |
| --- | --- |
| Attendee pages | The page each Deck's title-slide QR code opens: the six prompts, the in-room exercise, GhosType shortcuts, the slides and the full skills. [English](https://evanscastonguay.github.io/talks/en/), [French](https://evanscastonguay.github.io/talks/fr/); https://evanscastonguay.github.io/talks/ opens the English one. Built from `talks/<talk>/page.html` by `python scripts/publish.py build <site>` |
| [talk.md](talk.md) | "The Map: AI-Assisted Development", a 45-minute talk script with slide notes |
| [training/](training/) | Practice guides for steps 3 (define), 4 (solutions) and 5 (plan), with examples and exercises |
| [talks/](talks/) | English sources: each talk's Deck source (PPTX with speaker notes), its Attendee page template, its translation files, its addresses (Attendee pages, Walkthroughs and the GhosType listing, from which the build makes the Deck's QR codes) and each language's full PDF (exported by PowerPoint with `python scripts/export-pdfs.py talks/<talk>`). Build a language with `python scripts/build.py talks/<talk> <language> <out>`; see [TRANSLATING.md](TRANSLATING.md) and [GLOSSARY.md](GLOSSARY.md) |
| Slides | "Solving problems with an AI agent" (« Résoudre des problèmes avec un agent IA »), as PPTX with speaker notes, full PDF and light PDF, in English and French. View them from the [English](https://evanscastonguay.github.io/talks/en/) or [French](https://evanscastonguay.github.io/talks/fr/) Attendee page, or download every language from the [latest release](https://github.com/evanscastonguay/talks/releases/latest) (`solving-problems-with-an-ai-agent-<language>.pptx`, `.pdf`, `-web.pdf`). A change to a Deck's sources or full PDFs on `main` publishes a new release. See the talk's [README](talks/solving-problems-with-an-ai-agent/README.md) |

The training guides refer to `skills/<name>/SKILL.md`; those files are in [evanscastonguay/skills](https://github.com/evanscastonguay/skills).

## Tests

`pip install -r scripts/requirements.txt`, then `python -m pytest`. CI runs them on every pull request. `tests/fixtures/` keeps the French deck as presented on 2026-12-01, which the French build must match; it is never published.

## License

MIT, see [LICENSE](LICENSE).
