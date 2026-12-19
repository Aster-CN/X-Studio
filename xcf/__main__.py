"""CLI for the XCF compiler kernel: python -m xcf <command> ..."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .diagnostics import BackendError, DiagnosticError
from .driver import Compiler, build_file, compile_file, load_source
from .backends.cpp import ROOT


def _inside_root(path: Path) -> bool:
    try:
        path.resolve().relative_to(ROOT)
        return True
    except ValueError:
        return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m xcf", description="XCF-0 编译器内核框架（实验首片，不是完整 X）")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, helptext in (("check", "只运行前端、语义检查并显示 IR 概况"),
                           ("ir", "输出规范化 IR JSON，不调用后端"),
                           ("emit-cpp", "从 IR 发射 C++ 文本，不调用 g++")):
        cmd = sub.add_parser(name, help=helptext)
        cmd.add_argument("source")
        if name != "check":
            cmd.add_argument("-o", "--output")
    build = sub.add_parser("build", help="经 C++ 借用后端构建原生 exe")
    build.add_argument("source")
    build.add_argument("-o", "--output", required=True)
    build.add_argument("--backend", default="cpp")
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            result = build_file(args.source, args.output, backend=args.backend)
            print(f"BUILT {result.output} [backend={result.backend}]")
            return 0
        text, source_name = load_source(args.source)
        compiler = Compiler()
        if args.command == "check":
            module = compiler.frontend(text, source_name)
            print(
                f"CHECK OK {source_name}: functions={len(module.functions)} "
                f"statements={len(module.statements)} features={','.join(sorted(module.features))}"
            )
            return 0
        if args.command == "ir":
            module = compile_file(args.source)
            rendered = json.dumps(module.to_obj(), ensure_ascii=False, indent=2) + "\n"
        else:
            rendered = compiler.emit_text(text, source_name)
        if args.output:
            out = Path(args.output).resolve()
            if not _inside_root(out):
                raise BackendError(f"输出必须留在 {ROOT} 内：{out}", code="XCF9003")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(rendered, encoding="utf-8", newline="\n")
            print(f"WROTE {out}")
        else:
            sys.stdout.write(rendered)
        return 0
    except DiagnosticError as exc:
        print(exc.render(), file=sys.stderr)
        return 2
    except BackendError as exc:
        print(exc.render(), file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
