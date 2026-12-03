# Glossary

**Deck**: one talk in one language, a PPTX and PDF pair, with the speaker notes in the PPTX. A talk has one Deck per language.

**Deck source**: the English Deck's PPTX, `talks/<talk>/deck.pptx`. It is the only Deck anyone edits; every other Deck is built from it.

**Attendee page**: the web page a Deck's title-slide QR code opens, one per language. It gives the step prompts, the GhosType Triggers that come preinstalled for each step, the slides and the full skills.

**Trigger**: the short name typed in ChatGPT, for example `/s2-clarify`, that GhosType turns into a full request. Each of GhosType's six Default quickprompts has one, `/s1-explore` to `/s6-implement`.

**Walkthrough**: the page on docs.ghostype.ca, one per language, showing one real ChatGPT conversation that applies GhosType's six Default quickprompts to one task. A Deck's closing-slide QR code opens it.

**Addresses file**: `talks/<talk>/addresses.json`, each language's Attendee page, Walkthrough and GhosType listing addresses. It also lists the talk's languages, and the build makes the Deck's QR codes from it.

**Translation file**: the strings of one source in one language, `talks/<talk>/translations/<language>/deck.json`, keyed by the English text. An agent fills it in and a person reviews it; see [TRANSLATING.md](TRANSLATING.md).
