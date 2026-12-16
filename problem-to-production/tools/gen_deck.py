#!/usr/bin/env python3
"""Make the trainer deck: one slide per visual journey picture, with the trainer notes as speaker notes.

    python3 problem-to-production/tools/gen_deck.py      (needs python-pptx and Pillow; run gen_journey.py first)

The notes come from the "For trainers" panels in visual-journey/README.md, so edit them there.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent
JOURNEY = MODULE / "visual-journey"
OUT = JOURNEY / "trainer-deck.pptx"

EXTRA_NOTES = {
    "00-journey-map.png": "Read it by column. Ask: which phase does your team skip today? "
                          "The two arrows at the bottom: production is a loop, not a finish line.",
    "09-docker-flow.png": "Reveal one lane at a time. Ask: what is different about shipping a model, not code? "
                          "Then: someone steals a deploy token, what stops them? (admission control)",
    "10-cloud-decision.png": "Residency first, estate second. Give each group a country and an estate; "
                             "ten minutes to walk the tree and write an ADR.",
    "11-cloud-map.png": "The design did not change. Only the names did. Ask: which row would you check "
                        "again before you sign, and who would you ask?",
}


def trainer_notes(readme: str) -> dict[str, str]:
    """Map each phase picture to the text of its 'For trainers' panel."""
    notes = {}
    for section in readme.split("\n## ")[1:]:
        image = re.search(r"\(images/(\d\d-[\w-]+\.png)\)", section)
        start = section.find("For trainers</strong></summary>")
        end = section.find("</details>", start)
        if image and start >= 0 and end > start:
            panel = section[start:end].split("</summary>", 1)[1]
            text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", panel)   # keep link text only
            notes[image.group(1)] = re.sub(r"\*\*|`", "", text).strip()
    return notes


def main() -> int:
    try:
        from PIL import Image
        from pptx import Presentation
        from pptx.util import Emu, Pt
    except ImportError:
        print("Install python-pptx and Pillow: pip install python-pptx pillow")
        return 1
    readme = (JOURNEY / "README.md").read_text(encoding="utf-8")
    notes = {**trainer_notes(readme), **EXTRA_NOTES}
    deck = Presentation()
    deck.slide_width, deck.slide_height = Emu(12192000), Emu(6858000)     # 16:9
    title = deck.slides.add_slide(deck.slide_layouts[0])
    title.shapes.title.text = "From problem to production"
    title.placeholders[1].text = "The visual journey: one picture per phase\nBrightly Bank worked example"
    for image in sorted((JOURNEY / "images").glob("*.png")):
        slide = deck.slides.add_slide(deck.slide_layouts[6])               # blank
        with Image.open(image) as im:
            w, h = im.size
        scale = min(deck.slide_width / w, deck.slide_height / h)
        width, height = int(w * scale), int(h * scale)
        slide.shapes.add_picture(str(image), (deck.slide_width - width) // 2,
                                 (deck.slide_height - height) // 2, width, height)
        frame = slide.notes_slide.notes_text_frame
        frame.text = notes.get(image.name, "")
        for paragraph in frame.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(14)
    deck.save(OUT)
    print(f"wrote {OUT.relative_to(MODULE)} ({len(deck.slides)} slides)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
