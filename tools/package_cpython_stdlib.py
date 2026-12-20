"""Add CPython's standard library to an existing frozen X Studio build.

The portable X Studio bundle carries CPython 3.14 as a *borrowed* runtime.
PyInstaller only collected modules that X Studio itself imports; this helper
completes that borrowed interpreter so user Python programs can also use the
ordinary standard library.  It is a packaging tool, not an X standard library,
and it does not download or install anything.

Usage (from the repository root, after a PyInstaller onedir build):

  python -B -X utf8 tools/package_cpython_stdlib.py --bundle .tmp/final-dist/XStudio
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path


EXCLUDED_TOP = {"site-packages", "test"}


def copy_stdlib(lib_dir: Path, destination: Path) -> tuple[int, int]:
    """Copy pure-Python stdlib and data (no site packages, tests or caches)."""
    count = 0
    total = 0
    for source in sorted(lib_dir.rglob("*")):
        if not source.is_file():
            continue
        relative = source.relative_to(lib_dir)
        if relative.parts[0] in EXCLUDED_TOP or "__pycache__" in relative.parts:
            continue
        if source.suffix.lower() in {".pyc", ".pyo", ".pdb"}:
            continue
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        count += 1
        total += source.stat().st_size
    return count, total


def copy_extensions(dll_dir: Path, destination: Path) -> tuple[int, int]:
    """Add non-debug extension modules and their runtime DLL companions."""
    count = 0
    total = 0
    for source in sorted(dll_dir.iterdir()):
        if not source.is_file() or source.suffix.lower() not in {".pyd", ".dll"}:
            continue
        stem = source.stem.lower()
        # The interpreter's *t* builds are debug extensions; _test* are for
        # CPython's own test suite and are not part of its public stdlib.
        if stem.endswith("t-win_amd64") or stem.startswith("_test") or stem == "_ctypes_test":
            continue
        shutil.copy2(source, destination / source.name)
        count += 1
        total += source.stat().st_size
    return count, total


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path,
                        help="PyInstaller onedir folder containing _internal")
    parser.add_argument("--python-prefix", type=Path, default=Path(sys.base_prefix),
                        help="CPython installation whose Lib and DLLs are borrowed")
    args = parser.parse_args(argv)
    bundle = args.bundle.resolve()
    internal = bundle / "_internal"
    lib_dir = args.python_prefix.resolve() / "Lib"
    dll_dir = args.python_prefix.resolve() / "DLLs"
    if not internal.is_dir() or not lib_dir.is_dir() or not dll_dir.is_dir():
        parser.error("bundle/_internal or the CPython Lib/DLLs directories are missing")
    destination = internal / "pylib"
    if destination.exists():
        shutil.rmtree(destination)
    stdlib_count, stdlib_bytes = copy_stdlib(lib_dir, destination)
    ext_count, ext_bytes = copy_extensions(dll_dir, internal)
    result = {
        "bundle": str(bundle),
        "borrowed_python_prefix": str(args.python_prefix.resolve()),
        "stdlib_directory": str(destination),
        "stdlib_files": stdlib_count,
        "stdlib_bytes": stdlib_bytes,
        "extension_files": ext_count,
        "extension_bytes": ext_bytes,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
