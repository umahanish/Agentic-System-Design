"""Rebuild labs/exercises/ from labs/solutions/: keep each function's signature and docstring,
replace its body with a TODO. Run after you change a solution:

    python3 production-llm-blueprint/tools/make_exercises.py

Uses the Machine Learning Foundations generator, so every module's exercises look alike.
"""

import importlib.util
from pathlib import Path

LABS = Path(__file__).resolve().parents[1] / "labs"
_spec = importlib.util.spec_from_file_location(
    "mlf_make_exercises", LABS.parents[1] / "ml-foundations" / "tools" / "make_exercises.py")
_shared = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_shared)
exercise_text = _shared.exercise_text


if __name__ == "__main__":
    for solution in sorted((LABS / "solutions").glob("lab*.py")):
        (LABS / "exercises" / solution.name).write_text(exercise_text(solution), encoding="utf-8")
        print("wrote exercises/" + solution.name)
