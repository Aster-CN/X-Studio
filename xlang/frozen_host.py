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


def _prepare_imports(user_entry: str) -> None:
    """Give user code normal cwd/script precedence and expose bundled stdlib.

    PyInstaller's frozen import path only contains the modules X Studio itself
    happens to import.  The portable build deliberately ships the rest of the
    borrowed CPython standard library as ``python314.zip`` next to it; append
    that archive behind the user's entry so ordinary scripts can import
    ``hmac``, ``sqlite3``, ``unittest`` and friends as they do under CPython.
    """
    root = Path(getattr(sys, "_MEIPASS", ""))
    # A directory is preferred so packages carrying small data files (venv's
    # launchers, ensurepip's wheels, pydoc_data) also work in the portable
    # build.  The zip remains supported for a smaller archive-only bundle.
    bundled_library: Path | None = None
    for bundled in (root / "pylib", root / "python314.zip"):
        if bundled.exists():
            text = str(bundled)
            if text not in sys.path:
                sys.path.insert(0, text)
            bundled_library = bundled
            break
    if bundled_library is not None and bundled_library.is_dir():
        # PyInstaller's frozen importer takes precedence for packages that
        # X Studio itself already imported (for example json and ctypes).
        # Those packages were collected only partially; let their existing
        # package objects see the complete standard-library folder too, so
        # ``-m json.tool`` and ``ctypes.wintypes`` resolve just like CPython.
        for name, module in list(sys.modules.items()):
            holder = getattr(module, "__path__", None)
            if not isinstance(holder, list):
                continue
            candidate = bundled_library.joinpath(*name.split("."))
            text = str(candidate)
            if candidate.is_dir() and text not in holder:
                holder.append(text)
    # CPython puts the script's directory, or an empty entry meaning the current
    # directory for -c/-m, at the front of sys.path.  Frozen PyInstaller instead
    # starts with its internal archives/executable directory.
    sys.path.insert(0, user_entry)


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
            _prepare_imports("")
            exec(compile(args[1], "<xstudio-python-c>", "exec"),
                 {"__name__": "__main__", "__builtins__": builtins})
            return 0
        if args[0] == "-m":
            if len(args) < 2:
                print("xstudio python host: -m needs a module", file=sys.stderr)
                return 2
            module = args[1]
            sys.argv = [module, *args[2:]]
            _prepare_imports("")
            runpy.run_module(module, run_name="__main__", alter_sys=True)
            return 0
        script = args[0]
        sys.argv = args
        _prepare_imports(str(Path(script).resolve().parent))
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
