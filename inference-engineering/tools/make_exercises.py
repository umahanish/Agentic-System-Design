"""Rebuild labs/exercises/ from labs/solutions/: keep each function's signature and docstring,
replace its body with a TODO. Run after you change a solution:

    python3 tools/make_exercises.py
"""

import ast
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / "labs"


def strip(source: str) -> str:
    tree = ast.parse(source)
    lines = source.splitlines()
    cuts = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef):
            doc = node.body[0] if node.body and isinstance(node.body[0], ast.Expr) and isinstance(
                getattr(node.body[0], "value", None), ast.Constant) else None
            keep_to = doc.end_lineno if doc else node.body[0].lineno - 1
            cuts.append((keep_to, node.end_lineno, node.col_offset + 4, node.name))
    for keep_to, end, indent, name in reversed(cuts):
        lines[keep_to:end] = [" " * indent + f'raise NotImplementedError("TODO: write {name}()")']
    return "\n".join(lines) + "\n"


def main() -> None:
    out = HERE / "exercises"
    out.mkdir(exist_ok=True)
    for src in sorted((HERE / "solutions").glob("lab*.py")):
        text = src.read_text()
        text = text.replace('"""Lab', '"""Exercise for lab', 1)
        (out / src.name).write_text(strip(text))
        print("wrote", (out / src.name).relative_to(HERE.parent))


if __name__ == "__main__":
    main()
