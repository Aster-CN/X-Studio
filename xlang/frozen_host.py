"""Use X Studio's bundled CPython as the optional Python-work-mode host.

The self-contained Windows build is a PyInstaller onedir application. It
already carries CPython for X Studio itself; this module lets the same frozen
executable run a Python subprocess for the borrowed Python work mode. It is
not a new compiler or an independent CPython installer.
"""
from __future__ import annotations

from pathlib import Path
import builtins
import os
import runpy
import sys
import traceback

HOST_FLAG = "--xstudio-python-host"


def is_frozen_app() -> bool:
    """True only inside the packaged application, not a source checkout."""
    return bool(getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None))


def python_argv(*args: str) -> list[str]:
    """Build a subprocess argv that runs Python through the current host."""
    if is_frozen_app():
        return [sys.executable, HOST_FLAG, *args]
    # Normal development checkout: the existing borrowed interpreter.
    return [_source_python(), "-B", "-X", "utf8", *args]


def _source_python() -> str:
    executable = Path(sys.executable) if sys.executable else None
    if executable is None:
        raise FileNotFoundError("no CPython interpreter is available")
    plain = executable.with_name("python.exe")
    candidate = plain if plain.is_file() else executable
    return str(candidate)


def _restore_stdio() -> None:
    """Windowed bootloaders can hide sys.stdout; honour inherited OS handles.

    The GUI parent launches this worker with stdout/stderr pipes. Reopening
    fd 1/2 keeps result bytes visible without creating a console window.
    """
    for name, fd, mode in (("stdin", 0, "r"), ("stdout", 1, "w"), ("stderr", 2, "w")):
        if getattr(sys, name) is not None:
            continue
        try:
            stream = os.fdopen(fd, mode, encoding="utf-8", errors="replace", closefd=False)
        except OSError:
            stream = open(os.devnull, mode, encoding="utf-8")
        setattr(sys, name, stream)
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def run_host(argv: list[str]) -> int:
    """Execute ``-c``, ``-m`` or a script path with the bundled interpreter."""
    _restore_stdio()
    sys.dont_write_bytecode = True
    args = list(argv)
    if not args:
        print("xstudio python host: missing command", file=sys.stderr)
        return 2
    try:
        if args[0] == "-c":
            if len(args) < 2:
                print("xstudio python host: -c needs code", file=sys.stderr)
                return 2
            sys.argv = ["-c", *args[2:]]
            exec(compile(args[1], "<xstudio-python-c>", "exec"),
                 {"__name__": "__main__", "__builtins__": builtins})
            return 0
        if args[0] == "-m":
            if len(args) < 2:
                print("xstudio python host: -m needs a module", file=sys.stderr)
                return 2
            module = args[1]
            sys.argv = [module, *args[2:]]
            runpy.run_module(module, run_name="__main__", alter_sys=True)
            return 0
        script = args[0]
        sys.argv = args
        sys.path.insert(0, str(Path(script).resolve().parent))
        runpy.run_path(script, run_name="__main__")
        return 0
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        if isinstance(code, int):
            return code
        print(code, file=sys.stderr)
        return 1
    except BaseException:
        traceback.print_exc()
        return 1
