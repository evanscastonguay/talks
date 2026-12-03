# Solving problems with an AI agent

A talk (about 60 minutes, 32 slides) by Evans Castonguay for Master's students in innovation and finance, first given in French on 2026-12-01 as « Résoudre des problèmes avec un agent IA ». It teaches the six-step method of [evanscastonguay/skills](https://github.com/evanscastonguay/skills) to a non-technical audience.

## Slides and Attendee pages

Each language has an Attendee page, which the title slide's QR code opens, with the slides to view or download:

- English: https://evanscastonguay.github.io/talks/en/ ([light PDF](https://evanscastonguay.github.io/talks/en/solving-problems-with-an-ai-agent-web.pdf), [PowerPoint](https://evanscastonguay.github.io/talks/en/solving-problems-with-an-ai-agent.pptx), [PDF](https://evanscastonguay.github.io/talks/en/solving-problems-with-an-ai-agent.pdf))
- French: https://evanscastonguay.github.io/talks/fr/ ([light PDF](https://evanscastonguay.github.io/talks/fr/solving-problems-with-an-ai-agent-web.pdf), [PowerPoint](https://evanscastonguay.github.io/talks/fr/solving-problems-with-an-ai-agent.pptx), [PDF](https://evanscastonguay.github.io/talks/fr/solving-problems-with-an-ai-agent.pdf))

The [latest release](https://github.com/evanscastonguay/talks/releases/latest) holds every language's files, the language in each name: [English PowerPoint](https://github.com/evanscastonguay/talks/releases/latest/download/solving-problems-with-an-ai-agent-en.pptx), [English PDF](https://github.com/evanscastonguay/talks/releases/latest/download/solving-problems-with-an-ai-agent-en.pdf), [French PowerPoint](https://github.com/evanscastonguay/talks/releases/latest/download/solving-problems-with-an-ai-agent-fr.pptx), [French PDF](https://github.com/evanscastonguay/talks/releases/latest/download/solving-problems-with-an-ai-agent-fr.pdf); each `-web.pdf` is the light copy. Earlier versions, including the French deck as presented on 2026-12-01 (release `slides-2026-12-01`), are on the [releases page](https://github.com/evanscastonguay/talks/releases).

## Sources

This folder holds the English sources: the Deck source [deck.pptx](deck.pptx) (with the full speaker script in the notes), the Attendee page template [page.html](page.html), the [translations/](translations/) for each other language, the addresses [addresses.json](addresses.json) and each language's full PDF in [pdf/](pdf/), exported by PowerPoint. See [TRANSLATING.md](../../TRANSLATING.md).

A change on `main` to the Deck source, a Deck translation file, a picture, the addresses or a full PDF publishes a new release (`.github/workflows/release-slides.yml`); every change rebuilds the Attendee pages (`.github/workflows/pages.yml`).

## Structure

1. **Types of AI**: four nested circles (AI, machine learning, deep learning, generative AI), and where ChatGPT fits.
2. **How ChatGPT works**: training data, how it is built (read, imitate, practise), training vs inference, memory vs tools.
3. **Using it well**: the paradox, the context bridge, the smart-intern mental model, and the six steps applied to a finance example (Q3 budget variances), with an in-room exercise.

## QR codes

Each Deck has two QR codes, each with its address printed below it:

- on the title slide, the Attendee page in the Deck's language (above);
- on the closing slide, the Walkthrough in the Deck's language: https://docs.ghostype.ca/example (English), https://docs.ghostype.ca/exemple (French), a real ChatGPT conversation through the six steps with the GhosType QuickPrompts Chrome extension.

The French deck as presented on 2026-12-01 had both on its closing slide instead: the skills, https://github.com/evanscastonguay/skills, which still works, and the extension's Chrome Web Store listing, https://chromewebstore.google.com/detail/ghostype-quickprompts-for/oigaibkppeamhdagigbnleokjolbdmfa.

## Notes

- The finance examples are illustrative scenarios, labelled as such on the slides. They are not real events.
- Company names on the title and bio slides are part of the speaker's public bio. They are not client or project data.
- Third-party figures (3Blue1Brown, A. Karpathy, L. P. Zhuhadar) are redrawn rather than copied, and credited on the slides and in the notes.
- Thanks to Christopher Dufort, Garrick Ing, William Bille, Marie-Michelle Corrigan, Guillaume Mathias, Philippe Hébert and Joseph Massarelli.
