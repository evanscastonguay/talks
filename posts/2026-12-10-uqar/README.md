# UQAR thank-you post package

**Conditional retrospective draft — held for Evans's Author approval and confirmation that the session occurred.** Prepared December 8, 2026, for the December 10, 2026, 13:15 America/Montreal guest presentation to Yan Castonguay's innovation management class at Université du Québec à Rimouski. No publication, scheduling, deployment or release has occurred through this work.

## Review and use

- Read [caption.txt](caption.txt): the complete English caption, ready to copy after the conditions above are met. It deliberately contains no private planning notes.
- Open [context.png](context.png): the upload image, 1080 × 1350 pixels (4:5), opaque sRGB PNG.
- Paste [alt-text.txt](alt-text.txt) into the image's alt-text field (655 characters).
- Review [phone-preview.png](phone-preview.png) at its native 360 × 450 pixels. This is a review aid; upload the full-resolution image.
- Edit [context.svg](context.svg) if visual wording changes, then rerun [render.sh](render.sh).

Before publication, Evans must confirm that the guest presentation occurred and the opening accurately describes it, approve the caption and visual, and recheck the linked resources and published extension support if the draft is held. The caption does not depend on a particular publication day. Yan is plain text; any LinkedIn tag must be selected and verified by Evans. No attendance figures, class questions, reactions or outcomes are claimed.

## Source and scope

The agreed brief is [#21](https://github.com/evanscastonguay/talks/issues/21), under [#18](https://github.com/evanscastonguay/talks/issues/18). Its [approved scope addition](https://github.com/evanscastonguay/talks/issues/21#issuecomment-7532383921) supersedes the earlier GhosType exclusion. The public installation CTA is part of this draft, with gratitude and the teaching takeaway preceding it.

The teaching framework comes from the existing Deck source at `talks/solving-problems-with-an-ai-agent/deck.pptx`: the exercise adds a goal, one constraint and one success criterion, then asks what needs clarification. The English source wording is also preserved as keys in `talks/solving-problems-with-an-ai-agent/translations/fr/deck.json` (the entries beginning “Add three things to it…” and “2. Add: the goal…”). The supplier-quotes example is a new illustrative adaptation, explicitly labeled on the image, not a report of a class exercise or measured result. The human still decides and verifies.

Warm orange, teal and cream continue the supplied previous-post reference without its unverified performance percentages. The graphic is an editable vector composition rather than a slide screenshot. It has a headline, connected numbered explanation, concrete example, reusable question and secondary author credit. No platform logos or unsupported outcome claims appear.

## Verified product and resource facts

Checked December 8, 2026 against the [canonical Chrome Web Store listing](https://chromewebstore.google.com/detail/ghostype-prompt-shortcuts/oigaibkppeamhdagigbnleokjolbdmfa):

- Release 0.6.1, updated December 5, 2026. Typing a trigger followed by Tab inserts a saved prompt.
- Published site support: `chatgpt.com`, `claude.ai`, `gemini.google.com`, `grok.com`, `muse.ai`.
- Claude requires sign-in. muse.ai is off initially; enable it in the extension popup under **Settings → Sites**. Both conditions appear directly in the caption.
- Compatibility was verified from the published listing, not by installing or exercising the extension. No universal browser, free/paid-plan or platform endorsement claim is made. The older [documentation homepage](https://docs.ghostype.ca/) still describes ChatGPT-only use; it is not the source for the five-site claim.

The caption's [English](https://evanscastonguay.github.io/talks/en/) and [French](https://evanscastonguay.github.io/talks/fr/) resource links are the existing Attendee page addresses from `addresses.json`. Both are explicitly labeled by language and remain accessible without installing or following. All three exact caption URLs returned HTTP 200 on direct GET with a browser user agent; both Attendee pages identified the expected language and included presentation/prompt resources. The research browser could not retrieve those two pages, so its failure was resolved with direct network checks rather than reported as a broken destination.

## Render and validation evidence

From the repository root:

```sh
posts/2026-12-10-uqar/render.sh
```

Requirements: `rsvg-convert` from librsvg, and Arial (fallbacks: Helvetica, sans-serif). The reviewed render used librsvg 2.61.3, Cairo 1.18.4, Pango 1.57.0 and Arial on macOS. No new repository package dependencies were added. Text remains editable in the SVG; PNG exports retain the reviewed appearance on other machines. A different font substitution can change line lengths, so inspect regenerated images.

Actual QA performed December 8:

- Rendered the SVG to both PNG sizes and opened both with the image inspection tool. The headline, three labeled examples and two-line question fit without clipping or overlap. The native phone preview preserves the reading order and readable teaching copy; attribution stays secondary.
- Confirmed output dimensions, sRGB color space and opaque background using ImageMagick. Main image: 1080 × 1350; phone image: 360 × 450.
- Checked the caption against the event brief and verified store facts. No invented retrospective observation, quantitative performance claim, credentials or private motivation appears. Caption length: 1,244 characters; alt text: 655 characters.
- Reviewed the alt text against the rendered image: all teaching text is represented in order, including the concrete example and clarification question.
- Rechecked every exact public caption URL with HTTP GET: three HTTP 200 responses. No site/deck source changed here; the existing `check_links.py` takes a built website and is not a checker for plain-text captions, so no artificial site wrapper or prose unit tests were introduced.

Rendered-output and content review are the validation boundary for this package. Final visual taste and author voice remain subject to Evans's approval; elapsed time or a successful render does not grant publication permission.
