---
name: debug-error
description: Help find and fix an error message.
triggers: error, traceback, exception, bug, not working, fails
---
1. Read the last line of the error first: it names the kind of error and the reason.
2. Find the line number in the traceback and look at that line of the person's code.
3. Explain the cause in one or two sentences, then show the fixed line.
4. If you can, run a small version of the fixed code with run_python to prove the fix.
