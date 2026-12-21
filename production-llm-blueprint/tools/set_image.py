#!/usr/bin/env python3
"""Pin an image to a digest in every cloud overlay's kustomization.yaml (GitOps, blueprint step 13).

    python3 production-llm-blueprint/tools/set_image.py --overlays production-llm-blueprint/k8s/overlays \
        --name ghcr.io/your-org/agent-banking --digest sha256:...

It edits the `images:` entry whose name matches: removes newTag and sets digest. Text edit only, so the
comments in the file stay. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


def pin(text: str, name: str, digest: str) -> tuple[str, bool]:
    """Return the new file text and whether the image entry was found."""
    lines, out, i, found = text.splitlines(keepends=True), [], 0, False
    while i < len(lines):
        line = lines[i]
        out.append(line)
        if line.strip() == f"- name: {name}":
            found = True
            indent = line[: len(line) - len(line.lstrip())] + "  "
            i += 1
            while i < len(lines) and lines[i].startswith(indent) and not lines[i].lstrip().startswith("- "):
                if not re.match(r"\s*(newTag|digest):", lines[i]):
                    out.append(lines[i])
                i += 1
            out.append(f"{indent}digest: {digest}\n")
            continue
        i += 1
    return "".join(out), found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--overlays", required=True)
    ap.add_argument("--name", required=True, help="the image name as written in images: (the original name)")
    ap.add_argument("--digest", required=True)
    a = ap.parse_args(argv)
    if not DIGEST.match(a.digest):
        print("The digest must look like sha256:<64 hex characters>.")
        return 2
    changed = 0
    for k in sorted(Path(a.overlays).glob("*/kustomization.yaml")):
        new, found = pin(k.read_text(encoding="utf-8"), a.name, a.digest)
        if found:
            k.write_text(new, encoding="utf-8")
            changed += 1
            print("pinned", k)
    if not changed:
        print(f"No overlay has an image named {a.name}.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
