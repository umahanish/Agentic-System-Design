# Accessibility

What this repository does for learners with disabilities, what it does not do yet, and what a trainer
can offer instead. Checked on December 14, 2026.

## What works

- Every one of the 144 SVG diagrams has a `<title>` or `aria-label`, so screen readers announce what it shows.
- Most diagrams have a text equivalent next to them: a Mermaid diagram (156 in the Markdown files), a table or a numbered list of the same steps.
- All labs run from the keyboard in a terminal, and every lab check prints its result as text.
- Lessons use plain headings and tables, which screen readers can navigate.

## Known gaps

| Gap | Who it affects | What to offer instead |
|---|---|---|
| 119 SVGs animate and most repeat indefinitely, with no pause control. SVG animation (SMIL) also ignores the operating system's "reduce motion" setting | Learners with vestibular disorders, attention-related disabilities or photosensitivity (WCAG 2.2.2 Pause, Stop, Hide) | The Mermaid diagram or table beside it; a still screenshot on the slide; tell learners at the start that animated pictures are optional |
| Colour contrast in the diagrams has not been measured | Learners with low vision or colour blindness | Read the labels aloud in the live session; the text equivalents carry the same information |
| Live demos and videos have no captions in the repository | Deaf and hard-of-hearing learners | Turn on live captions in the meeting tool; share the demo script (`demo-session.md`, trainer guides) |

## For trainers

- Ask about accessibility needs in the joining instructions, not on the day.
- Share the Markdown files, not only the slides: they work with screen readers and zoom.
- Say what a diagram shows, in words, before you point at it.

Please report an accessibility problem as an issue in this repository.
