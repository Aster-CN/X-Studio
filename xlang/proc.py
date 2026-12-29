"""Small subprocess runner that cleans up the whole Windows process tree.

Only used for borrowed toolchain commands and generated preview programs.
On Windows a Job Object with KILL_ON_JOB_CLOSE owns the launched process;
closing the Job therefore also closes grandchildren that inherited a pipe.
Other platforms use a new process group as a best-effort fallback.
"""
from __future__ import annotations

import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
from typing import Any


class _JobObject:
    """Own a Windows Job Object and assign the spawned process to it."""

    def __init__(self) -> None:
        self.handle: int | None = None
        self.kernel32: Any = None
        if os.name != "nt":
            return
        import ctypes
        from ctypes import wintypes

        class BasicLimitInformation(ctypes.Structure):
            _fields_ = [
                ("PerProcessUserTimeLimit", ctypes.c_longlong),
                ("PerJobUserTimeLimit", ctypes.c_longlong),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32),
            ]

        class IoCounters(ctypes.Structure):
            _fields_ = [
                ("ReadOperationCount", ctypes.c_ulonglong),
                ("WriteOperationCount", ctypes.c_ulonglong),
                ("OtherOperationCount", ctypes.c_ulonglong),
                ("ReadTransferCount", ctypes.c_ulonglong),
                ("WriteTransferCount", ctypes.c_ulonglong),
                ("OtherTransferCount", ctypes.c_ulonglong),
            ]

        class ExtendedLimitInformation(ctypes.Structure):
            _fields_ = [
                ("BasicLimitInformation", BasicLimitInformation),
                ("IoInfo", IoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t),
            ]

        self._ExtendedLimitInformation = ExtendedLimitInformation
        self._wintypes = wintypes
        self.kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
        self.kernel32.CreateJobObjectW.restype = wintypes.HANDLE
        self.kernel32.SetInformationJobObject.argtypes = [
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD,
        ]
        self.kernel32.SetInformationJobObject.restype = wintypes.BOOL
        self.kernel32.AssignProcessToJobObject.argtypes = [
            wintypes.HANDLE, wintypes.HANDLE,
        ]
        self.kernel32.AssignProcessToJobObject.restype = wintypes.BOOL
        self.kernel32.TerminateJobObject.argtypes = [
            wintypes.HANDLE, wintypes.UINT,
        ]
        self.kernel32.TerminateJobObject.restype = wintypes.BOOL
        self.kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        self.kernel32.CloseHandle.restype = wintypes.BOOL
        handle = self.kernel32.CreateJobObjectW(None, None)
        if not handle:
            return
        self.handle = handle
        info = ExtendedLimitInformation()
        # JOB_OBJECT_EXTENDED_LIMIT_INFORMATION == 9
        # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE == 0x2000
        info.BasicLimitInformation.LimitFlags = 0x2000
        if not self.kernel32.SetInformationJobObject(
            self.handle, 9, ctypes.byref(info), ctypes.sizeof(info)
        ):
            self.close()

    def assign(self, process: subprocess.Popen[Any]) -> bool:
        if not self.handle or self.kernel32 is None:
            return False
        return bool(self.kernel32.AssignProcessToJobObject(self.handle, int(process._handle)))  # type: ignore[attr-defined]

    def terminate(self) -> None:
        if self.handle and self.kernel32 is not None:
            self.kernel32.TerminateJobObject(self.handle, 1)

    def close(self) -> None:
        if self.handle and self.kernel32 is not None:
            self.kernel32.CloseHandle(self.handle)
        self.handle = None


class RunCancelled(Exception):
    """A foreground run was cancelled by its owner after tree cleanup.

    The byte output is whatever the process already wrote before termination;
    it is never silently discarded just because the run was interrupted.
    """

    def __init__(
        self,
        command: list[str],
        stdout: bytes | None,
        stderr: bytes | None,
    ) -> None:
        super().__init__("process run was cancelled")
        self.command = command
        self.stdout = stdout
        self.stderr = stderr


def run_clean(
    command: list[str],
    *,
    timeout: float,
    cancel_event: threading.Event | None = None,
    **kwargs: Any,
) -> subprocess.CompletedProcess[bytes]:
    """Run a command with a deadline and clean up its descendants.

    Captures bytes stdout/stderr like subprocess.run(capture_output=True).
    Raises subprocess.TimeoutExpired or RunCancelled only after the process
    tree has been terminated and its output pipes drained, so callers can
    safely report that the job is over.
    """
    if kwargs.pop("capture_output", False):
        kwargs["stdout"] = subprocess.PIPE
        kwargs["stderr"] = subprocess.PIPE
    job: _JobObject | None = None
    if os.name == "nt":
        job = _JobObject()
        try:
            process = subprocess.Popen(command, **kwargs)
        except Exception:
            job.close()
            raise
        assigned = job.assign(process)

        def terminate() -> None:
            # KILL_ON_JOB_CLOSE/terminate also removes descendants that
            # inherited a pipe after a successful parent exited early.
            if assigned:
                job.terminate()
            else:
                process.kill()
    else:
        process = subprocess.Popen(command, start_new_session=True, **kwargs)

        def terminate() -> None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except OSError:
                process.kill()

    # Drain output in a helper thread, while this thread watches the *parent*
    # exit independently.  A plain communicate(timeout=...) waits for pipe EOF,
    # which a grandchild can keep open after a successful parent already exited.
    # When that happens, terminate the job/process group and let the reader
    # reach EOF.  On a real timeout the same cleanup makes any partial output
    # available for the raised TimeoutExpired (never discard already-read bytes).
    result: dict[str, Any] = {}

    def read_pipes() -> None:
        try:
            result["value"] = process.communicate()
        except BaseException as exc:  # defensive: propagate on the main thread
            result["error"] = exc

    reader = threading.Thread(
        target=read_pipes, name="xlang-proc-output", daemon=True,
    )
    reader.start()
    deadline = time.monotonic() + max(0.0, float(timeout))
    timed_out = False
    cancelled = False
    try:
        while reader.is_alive():
            if cancel_event is not None and cancel_event.is_set():
                cancelled = True
                terminate()
                break
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                terminate()
                break
            reader.join(min(0.02, remaining))
            if reader.is_alive() and process.poll() is not None:
                # Successful/finished parent with an inherited pipe still open.
                # Kill lingering descendants first; their parent's return code
                # and already-written output remain intact.
                terminate()
                break
        reader.join(5)
        if reader.is_alive():
            # Last-resort cleanup for a pipe holder outside the job/group.
            terminate()
            reader.join(1)
        if "error" in result:
            raise result["error"]
        if "value" not in result:
            raise RuntimeError("process output reader did not finish after termination")
        stdout, stderr = result["value"]
        if cancelled:
            raise RunCancelled(command, stdout, stderr)
        if timed_out:
            raise subprocess.TimeoutExpired(
                command, timeout, output=stdout, stderr=stderr,
            )
        return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
    finally:
        if job is not None:
            # KILL_ON_JOB_CLOSE also removes descendants left behind by a
            # successful parent that exited early.
            job.close()
        if process.poll() is None:
            terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
