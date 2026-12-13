#!/usr/bin/env python3
"""Check a lab. Every failure says what to fix.

    python check.py 1              # check YOUR code in starter/ for Lab 1
    python check.py 3 --solution   # check the reference solution for Lab 3
    python check.py all            # every lab, one after another

Labs build on each other: Lab 3's end-to-end check needs your loop from Lab 1.
"""

from __future__ import annotations

import importlib
import inspect
import os
import subprocess
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
TITLES = {1: "The agent loop", 2: "Tools", 3: "The permission gate", 4: "Hooks", 5: "Context and compaction",
          6: "Subagents", 7: "Tracing", 8: "The eval harness", 9: "The live path (optional, no API calls)"}


def run_lab(n: int, impl: str) -> bool:
    sys.path[:0] = [os.path.join(HERE, impl), os.path.join(HERE, "support"), os.path.join(HERE, "tests")]
    print(f"Lab {n}: {TITLES[n]}   (checking {impl}/)")
    try:
        mod = importlib.import_module(f"test_lab{n:02d}")
    except NotImplementedError as e:
        print(f"  TODO  {e}")
        return False
    tests = sorted((f for name, f in inspect.getmembers(mod, inspect.isfunction)
                    if name.startswith("test_") and f.__module__ == mod.__name__),
                   key=lambda f: f.__code__.co_firstlineno)
    passed = 0
    for fn in tests:
        label = (fn.__doc__ or fn.__name__).strip().splitlines()[0]
        try:
            fn()
        except AssertionError as e:
            print(f"  FAIL  {label}\n        {e}")
        except NotImplementedError as e:
            note = str(e)
            if not note.startswith(f"Lab {n}"):
                note = f"this check needs an earlier lab first: {note}"
            print(f"  TODO  {label}\n        {note}")
        except Exception:
            last = traceback.format_exc().strip().splitlines()
            where = next((ln.strip() for ln in reversed(last) if ln.strip().startswith("File ")), "")
            print(f"  ERROR {label}\n        {last[-1]}\n        {where}")
        else:
            passed += 1
            print(f"  PASS  {label}")
    print(f"Result: {passed}/{len(tests)} passed.\n")
    return passed == len(tests)


def main(argv):
    impl = "solution" if "--solution" in argv else "starter"
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    if args[0] == "all":
        ok = True
        for n in TITLES:  # one process per lab, so each lab imports fresh modules
            r = subprocess.run([sys.executable, os.path.abspath(__file__), str(n)] + (["--solution"] if impl == "solution" else []))
            ok = ok and r.returncode == 0
        return 0 if ok else 1
    return 0 if run_lab(int(args[0]), impl) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
