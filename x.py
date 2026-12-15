#!/usr/bin/env python3
"""X 主体 v0 的命令行入口（宿主调度层，不是 X 语言源码）。

用法见 `python x.py --help`。它依赖 Python 标准库和 g++，不依赖 PATH 中的 g++。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))

import xcore  # noqa: E402
import xdisk  # noqa: E402


def _gib(n: int) -> str:
    return f"{n / xdisk.GIB:.2f} GiB"


def cmd_doctor(as_json: bool) -> int:
    snap = xcore.doctor_snapshot()
    gxx = snap["gxx"]
    storage = snap["storage"]
    ok = bool(gxx["executable"] and gxx["version"] and storage["ok"])
    if as_json:
        print(json.dumps(snap, ensure_ascii=False, indent=2))
    else:
        print("X 主体 v0 · doctor")
        print(f"  Python : {snap['python']['version']} | {snap['python']['executable']}")
        if gxx["executable"] and gxx["version"]:
            print(f"  g++    : {gxx['version']} | {gxx['executable']}")
        else:
            print(f"  g++    : 不可用 | {gxx['error'] or '未找到，请设置 X_GXX'}")
        print(
            f"  D:     : 可用 {_gib(storage['free_bytes'])} | 硬底线 {_gib(storage['floor_bytes'])} | "
            f"{'OK' if storage['floor_ok'] else 'BLOCKED'}"
        )
        print(
            f"  X 用量 : {storage['used_bytes']:,} B | 基线 {storage['quota_bytes']:,} B | "
            f"{'OK' if storage['baseline_ok'] else '超基线'}"
        )
        print(f"  结论   : {'READY' if ok else 'NOT READY'}")
    return 0 if ok else 4


_KIND_LABEL = {
    xcore.KIND_SOURCE: "源码 (.x)",
    xcore.KIND_LIBRARY: "库 (.xc)",
    xcore.KIND_EXTENSION: "扩展/兼容模块 (.xd)",
    xcore.KIND_PACKAGE: "打包输出",
}


def cmd_check(file: str, as_json: bool) -> int:
    info = xcore.classify_file(file)
    if as_json:
        print(json.dumps(info.as_dict(), ensure_ascii=False, indent=2))
        return 0
    print(f"文件 : {info.path.resolve()}")
    print(f"类型 : {_KIND_LABEL[info.kind]}")
    if info.kind == xcore.KIND_SOURCE:
        label = "headed（有头 C 风格，g++ 宿主）" if info.mode == "headed" else "headless（无头 py 风格，CPython 宿主）"
        print(f"模式 : {label}")
        print(f"模式头: 第 {info.directive_line + 1} 行")
        print("状态 : X0 主体可以运行")
    elif info.kind in (xcore.KIND_LIBRARY, xcore.KIND_EXTENSION):
        print("状态 : 命名已保留；X0 主体尚未实现加载器")
    else:
        print("状态 : 打包产物，不是源文件")
    return 0


def cmd_run(file: str, args: list[str]) -> int:
    if args and args[0] == "--":
        args = args[1:]
    result = xcore.run_source(file, args)
    if result.build is not None and result.build.rebuilt and result.build.warnings:
        print(result.build.warnings, file=sys.stderr)
    return result.exit_code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="x",
        description="X 主体 v0（托管阶段）：一个入口，两种模式；库与扩展只保留命名。",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="只读检查 Python、g++ 与存储红线")
    doctor.add_argument("--json", action="store_true", dest="as_json", help="输出 JSON")

    check = sub.add_parser("check", help="检查文件类型与 .x 的显式模式头")
    check.add_argument("file")
    check.add_argument("--json", action="store_true", dest="as_json", help="输出 JSON")

    run = sub.add_parser("run", help="运行 .x：headed 经 g++ 编译成 .exe，headless 由 CPython 执行")
    run.add_argument("file")
    run.add_argument("args", nargs=argparse.REMAINDER, help="传给被运行程序的参数（`--` 可选）")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    ns = parser.parse_args(argv)
    try:
        if ns.command == "doctor":
            return cmd_doctor(ns.as_json)
        if ns.command == "check":
            return cmd_check(ns.file, ns.as_json)
        if ns.command == "run":
            return cmd_run(ns.file, ns.args)
        parser.error(f"unknown command: {ns.command}")
        return 2
    except xcore.XError as exc:
        print(f"x: {exc}", file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
