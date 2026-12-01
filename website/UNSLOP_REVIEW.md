# Unslop review

Signs list: unslop by Damir Sokolovsky, CC BY 4.0, commit 620163e. Screenshots looked at (3 of 15 written by QA): qa/screenshots/desktop-home.png, phone-text-250.png, tablet-text-200.png, from the passing run before the fixes below.

## Signs found and fixed
- Copy, heading setting: the bit-plane strip for one case (Tip, March 2022, 4-bit) sat under the heading for the 5-month aggregate result. Moved it under its own heading, "One saved case: Tip column, March 2022, 4-bit strata".
- Type: automatic hyphenation split words and the checker path ("fre-quent", "check_ex-port.py"). Turned hyphenation off for body text and code.
- Chrome: the "Saved results loaded" status line had body weight and color and competed with the question. Set it to muted small text.

## Signs checked and not present
- Surfaces and color: no gradients, glows, blobs or glass; one neutral warm ramp; the apricot accent is used only for read-bit cells.
- Type: headings at weight 500, no uppercase tracked labels, no italic emphasis, figures in one mono face with tabular digits.
- Icons: none, no emoji.
- Spacing: 4 px steps; one row height and gap per strip and list.
- Copy: no greetings, exclamation marks or hype words; labels and buttons have no trailing periods; every number is a real value from claims.json or the validated month files.
- Components: no pills or badges; one chart (the bit-plane strip), one highlight color, mono labels.
- Hero: no badge above the headline, one primary action on the first screen, no social proof.
- Motion: one user-started, finite playback that changes cell fill only (200 ms ease-out); hidden under reduced motion.

## After the fixes
QA rerun: 41 of 41 checks pass (qa/qa-report.json). The screenshots were not reopened after the fixes, to stay within the 3-screenshot budget.
