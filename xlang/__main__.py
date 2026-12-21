"""CLI for X v0.1.1 Beta: check | ir | emit-cpp | build | native-compat | version | doctor."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from xcf.diagnostics import BackendError, DiagnosticError

from . import (M_COMPATIBILITY_GENERATION, X_GRAMMAR_GENERATION,
               X_LANGUAGE_VERSION, __version__)
from .driver import Compiler
from .multilang import host_dependencies


def _configure() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(newline="\n")
        except (AttributeError, ValueError):
            pass


def _write_text(path: str, text: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def _load(compiler: Compiler, source: str):
    from .driver import compile_file
    return compile_file(source)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -B -X utf8 -m xlang",
        description="X v0.1.1 Beta compiler (own front end + own native x86-64/PE64 backend; C++ backend retained for diagnosis)",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("version", help="print language/compiler version")
    sub.add_parser("info", help="show backend and borrowing boundary")
    p_doctor = sub.add_parser(
        "doctor", help="probe borrowed C/Python host dependencies without compiling"
    )
    p_doctor.add_argument("--json", action="store_true", dest="as_json")
    p_native = sub.add_parser(
        "native-compat",
        help="compile a declared C11/Python source subset with the owned native-x64 backend"
    )
    p_native.add_argument("language", choices=("c", "python"))
    p_native.add_argument("source")
    p_native.add_argument("-o", "--output", required=True)
    p_check = sub.add_parser("check", help="parse + static check + lower, no g++")
    p_check.add_argument("source")
    p_check.add_argument("--json", action="store_true", dest="as_json")
    p_ir = sub.add_parser("ir", help="print typed xcf-ir/0.2 JSON")
    p_ir.add_argument("source")
    p_ir.add_argument("-o", "--output")
    p_cpp = sub.add_parser("emit-cpp", help="emit generated C++20 text only")
    p_cpp.add_argument("source")
    p_cpp.add_argument("-o", "--output")
    p_build = sub.add_parser("build", help="build native Windows x64 PE (native backend by default)")
    p_build.add_argument("source")
    p_build.add_argument("-o", "--output")
    p_build.add_argument("--emit-cpp", dest="emit_cpp")
    p_build.add_argument("--backend", choices=("native", "cpp"), default="native")
    p_info = sub.choices["info"]
    p_info.add_argument("--backend", choices=("native", "cpp"), default="native")
    return parser


def main(argv: list[str] | None = None) -> int:
    _configure()
    args = build_parser().parse_args(argv)
    try:
        if args.command == "version":
            print(f"{X_LANGUAGE_VERSION}; compiler {__version__}; xcf-ir/0.2; "
                  f"grammar {X_GRAMMAR_GENERATION}; compat {M_COMPATIBILITY_GENERATION}")
            return 0
        if args.command == "doctor":
            dependencies = host_dependencies()
            ok = all(item.available for item in dependencies)
            if args.as_json:
                payload = {
                    "ok": ok,
                    "borrowed": True,
                    "tools": [
                        {
                            "language": item.language, "tool": item.tool,
                            "available": item.available, "executable": item.executable,
                            "version": item.version, "detail": item.detail,
                        }
                        for item in dependencies
                    ],
                }
                print(json.dumps(payload, ensure_ascii=False))
            else:
                print("X Studio 宿主兼容依赖检查（C/Python 暂为借用，不是内置；不编译用户代码）")
                for item in dependencies:
                    if item.available:
                        print(f"[READY] {item.language}: {item.tool} {item.version}")
                        print(f"        {item.executable}")
                    else:
                        print(f"[MISSING] {item.language}: 无法编译/运行；仍可编辑源文件。")
                        print(f"        {item.detail}")
                if not ok:
                    print("提示：补齐宿主依赖后重新检测；缺失时源文件仍可编辑和保存。")
            return 0 if ok else 3
        if args.command == "native-compat":
            from . import native_compat
            source_text = Path(args.source).read_text(encoding="utf-8")
            language = "C" if args.language == "c" else "Python"
            result = native_compat.build(
                language, source_text, args.source, Path(args.output)
            )
            print(
                f"BUILT {result} ({result.stat().st_size} bytes, backend=native-x64, "
                f"source-subset={language}-compat-0.1, no GCC/CPython code generation)"
            )
            return 0
        backend_name = getattr(args, "backend", "native")
        if args.command == "emit-cpp":
            backend_name = "cpp"
        if backend_name == "native":
            from .backends.native import NativeBackend
            backend = NativeBackend()
        else:
            from .backends.cpp import CppBackend
            backend = CppBackend()
        compiler = Compiler(backend)
        if args.command == "info":
            info = compiler.backend.info
            print(f"language: {X_LANGUAGE_VERSION}")
            print(f"compiler: {__version__}")
            print(f"grammar-generation: {X_GRAMMAR_GENERATION}")
            print(f"compatibility-generation: {M_COMPATIBILITY_GENERATION}")
            print(f"backend: {info.name}; {info.artifact_kind}")
            print("borrowed: " + "; ".join(info.borrowed))
            print("owned-by-project: " + "; ".join(info.owned))
            if backend_name == "native":
                print("alternative: cpp (temporary g++/C++ backend, retained for explicit diagnosis)")
            return 0
        module = _load(compiler, args.source)
        if args.command == "check":
            result = {
                "ok": True, "language": X_LANGUAGE_VERSION, "ir": module.format,
                "source": module.source, "functions": len(module.functions),
                "statements": len(module.statements),
                "symbols": [{"name": n, "type": t.value} for n, t in module.symbols],
                "uses_gui": module.uses_gui,
            }
            if args.as_json:
                print(json.dumps(result, ensure_ascii=False))
            else:
                kinds = "GUI" if module.uses_gui else "console"
                print(
                    f"OK {args.source}: {X_LANGUAGE_VERSION}; {len(module.functions)} function(s), "
                    f"{len(module.statements)} top-level statement(s), {len(module.symbols)} variable(s), "
                    f"{kinds}; {module.format}"
                )
            return 0
        if args.command == "ir":
            text = module.to_json()
            if args.output:
                _write_text(args.output, text)
                print(f"WROTE {args.output} ({len(text.encode('utf-8'))} bytes)")
            else:
                sys.stdout.write(text)
            return 0
        if args.command == "emit-cpp":
            text = compiler.emit(module)
            if args.output:
                _write_text(args.output, text)
                print(f"WROTE {args.output} ({len(text.encode('utf-8'))} bytes)")
            else:
                sys.stdout.write(text)
            return 0
        if args.command == "build":
            target = args.output or str(Path(args.source).with_suffix(".exe"))
            if args.emit_cpp:
                from .backends.cpp import CppBackend
                _write_text(args.emit_cpp, Compiler(CppBackend()).emit(module))
            result = compiler.build_ir(module, target)
            print(
                f"BUILT {result} ({result.stat().st_size} bytes, backend={compiler.backend.info.name}, "
                f"{'GUI' if module.uses_gui else 'console'})"
            )
            return 0
        print("unknown command", file=sys.stderr)
        return 2
    except DiagnosticError as exc:
        print(exc.render(), file=sys.stderr)
        return 1
    except BackendError as exc:
        print(exc.render(), file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error XIO0001: {exc}", file=sys.stderr)
        return 2
    except (UnicodeError, ValueError) as exc:
        print(f"error XNC0001: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
