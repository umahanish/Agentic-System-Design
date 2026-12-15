"""Rebuild labs/exercises/ from labs/solutions/: keep each function's signature and docstring,
replace its body with a TODO. Run after you change a solution:

    python3 tools/make_exercises.py

Uses the same `strip()` as Inference Engineering, so both modules' exercises look alike.
"""

import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parent.parent
HERE = MODULE / "labs"
_SHARED = MODULE.parent / "inference-engineering" / "tools" / "make_exercises.py"
_spec = importlib.util.spec_from_file_location("ie_make_exercises", _SHARED)
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)


def exercise_text(solution: Path) -> str:
    """The exercise file for one solution file."""
    return _shared.strip(solution.read_text().replace('"""Lab', '"""Exercise for lab', 1))


def main() -> None:
    out = HERE / "exercises"
    out.mkdir(exist_ok=True)
    for src in sorted((HERE / "solutions").glob("lab*.py")):
        (out / src.name).write_text(exercise_text(src))
        print("wrote", (out / src.name).relative_to(MODULE))


if __name__ == "__main__":
    main()
