"""Load a lab's reference solution by path, so the tools here run the same rules students write.

    gate = lab("lab06")          # labs/solutions/lab06.py
    gate = lab("lab06", mine=True)  # labs/exercises/lab06.py, once you have written it
"""

import importlib.util
from pathlib import Path

LABS = Path(__file__).resolve().parents[1] / "labs"


def lab(name: str, mine: bool = False):
    folder = "exercises" if mine else "solutions"
    spec = importlib.util.spec_from_file_location(f"plb_{folder}_{name}", LABS / folder / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
