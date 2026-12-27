# sandbox/

`runner.py` runs a short Python program in a fresh folder under `workspace/`, as a separate process with
an empty environment, a time limit and (on Linux and macOS) memory and CPU limits. The agent's
`run_python` tool and the `/run` command use it.

Try it: `python -m sandbox.runner` (from `coding-agent/`) prints `{'exit_code': 0, 'stdout': '45\n', ...}`.

It keeps honest mistakes apart from the agent; it does not stop a determined attacker. In the
container it also runs as a non-root user on a read-only file system. For code from strangers, run each
program in its own short-lived container (see blueprint step 08).
