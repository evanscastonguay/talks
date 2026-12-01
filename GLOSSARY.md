# Glossary

**Deck**: one talk in one language, a PPTX and PDF pair, with the speaker notes in the PPTX. A talk has one Deck per language.

**Deck source**: the English Deck's PPTX, `talks/<talk>/deck.pptx`. It is the only Deck anyone edits; every other Deck is built from it.

**Attendee page**: the web page a Deck's closing QR code opens, one per language. It gives the step prompts, how to save them as shortcuts, the slides and the full skills.

**Translation file**: the strings of one source in one language, `talks/<talk>/translations/<language>/deck.json`, keyed by the English text. An agent fills it in and a person reviews it; see [TRANSLATING.md](TRANSLATING.md).
