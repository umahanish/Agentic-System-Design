"""Process helpers that work the same on Windows, Linux and macOS."""
from __future__ import annotations

import os
import signal
import subprocess

IS_WINDOWS = os.name == "nt"
SUPERVISOR_PID_ENV = "HUB_SUPERVISOR_PID"


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if IS_WINDOWS:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return code.value == 259   # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill_pid(pid: int) -> None:
    if not pid_alive(pid):
        return
    if IS_WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def supervisor_gone() -> bool:
    """True when this process was started by the supervisor and the supervisor has died.

    On Windows, ending a process (Task Manager, Task Scheduler's End, taskkill /F) does not
    end its children. Without this check the servers would keep running and hold the ports.
    """
    pid = os.environ.get(SUPERVISOR_PID_ENV, "")
    return pid.isdigit() and not pid_alive(int(pid))
