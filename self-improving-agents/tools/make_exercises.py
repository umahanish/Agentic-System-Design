"""Rebuild labs/exercises/ from labs/solutions/: keep each function's signature and docstring,
replace its body with a TODO. Run after you change a solution:

    python3 self-improving-agents/tools/make_exercises.py

Uses the same `strip()` as Inference Engineering, so every module's exercises look alike.
"""

import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent
LABS = MODULE / "labs"
_spec = importlib.util.spec_from_file_location(
    "ie_make_exercises", MODULE.parent / "inference-engineering" / "tools" / "make_exercises.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)


def exercise_text(solution: Path) -> str:
    """The exercise file for one solution file."""
    return _shared.strip(solution.read_text(encoding="utf-8").replace('"""Lab', '"""Exercise for lab', 1))


def main() -> None:
    for src in sorted((LABS / "solutions").glob("lab*.py")):
        out = LABS / "exercises" / src.name
        out.write_text(exercise_text(src), encoding="utf-8")
        print("wrote", out.relative_to(MODULE.parent))


if __name__ == "__main__":
    main()
