# UI spec: bit-plane worksheet

## Audience and job
A database researcher, most likely the paper's authors or their students, who wants to know in under a minute what was checked, what was added and how much to trust it. Their job on the page: read the question and the paper's result, see our patched-layout result with its interval, then open one real taxi-column case and see where each layout's scan stops.

## Research object and visual direction
The paper is about the bits a bit-sliced scan reads before it can stop. The object is a column of integers cut into bit planes, read from the top bit down. The page looks like a printed worksheet for that object: warm paper, ink text, hairline rules, and one shaded strip per layout. The only rich moment is the strip, where apricot cells mark bits read and outlined cells mark bits stored but not read.

- Product: an independent bit-count study of DFE against a patched INT layout, for database researchers.
- Character: exact, plain, a little warm.
- World: lab notebooks and register printouts; paper, pencil hairlines, one marker color.
- Moment: the bit-plane strip in the case inspector.
- Signature: the bit-plane strip, reused in small form beside the primary result.

## Type pairing
Seravek (system stack, falls back to Avenir Next, then system sans) for headings and text at weights 400 and 500. Menlo (falls back to ui-monospace) for figures, bit widths and the strip labels, with tabular figures. Scale: 14, 16, 20, 28, 36 px. Body line height 1.55.

## Palette and contrast
Declared in palette.json, all pairs pass (text at least 4.5, lines at least 3). Light: paper #f7f5f0, raised #efebe3, ink #1f1c19, muted #5c554c, cell outline #6f675d, link and focus #8a3a10, accent fill #ffbb99 (registered accent). Dark: night #191715, raised #24211e, ink #efe9e1, muted #b6ada1, outline #8f867a, link and focus #ffbb99. Ink text always sits on the apricot fill, never apricot text on paper.

## Spacing
4 px grid: 4, 8, 12, 16, 24, 32, 48. Section gap 48, inside a group 12 to 16. Content column 44 rem; the inspector widens to 64 rem.

## Layout archetype
Single worksheet column. First screen: question, the paper's result, our result with its interval and month count, the control, one saved example (the Tip column at the 0.9 quantile in March) and one action (open the case inspector). Then disclosures: the paper, our study, the application, methods and limits, evidence, sources and licenses.

## Signature visualisation
The bit-plane strip. For the chosen case, three rows (INT, DFE, PATCH). Each row draws one outlined cell per stored bit (the layout's width) and fills the cells up to the measured bits per value, with the last cell filled in part. The number at the row end is the measured value. This is the single measured chart.

## Control states
Selects and buttons are 44 px tall, 1 px outline border, focus ring 2 px in the link color with a 2 px offset. Pressed: background steps to raised. Disabled: muted text, no fill. Pin button toggles to "Unpin" once a case is pinned.

## Motion
One user-started playback: "Step through constants" walks the five quantiles of the current column, one step per 900 ms, then stops. Pause button and a text state. It pauses when the tab is hidden. Under reduced motion the play button is hidden and the strip shows the chosen case without animation. Strip cells change fill only, no movement.

## Copy tone
Plain sentences with denominators. No hype, no exclamation marks, sentence case labels. Every headline number comes from claims.json; case values in the inspector come from the validated month files through data.json.

## References used
1. The paper's own bit-sliced layout figures (Prammer and Patel, SIGMOD, DOI 10.1145/3626751): decided that the strip reads top bit first, left to right.
2. Unslop signs list (Damir Sokolovsky, CC BY 4.0): decided quiet chrome, one accent, no uppercase tracked labels.
3. Printed register dumps in hardware manuals: decided the monospace figures and hairline cell grid.
4. Tufte-style small multiples: decided the pinned case sits as a second strip under the same scale rather than a second chart.
