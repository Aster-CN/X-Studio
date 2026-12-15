#!/usr/bin/env python3
"""xdisk — X 项目本地存储预检守卫（只读，不写盘）。

规则（见 docs/01-并线协议.md）：
  * L0 硬红线：D 盘可用空间在本次申请之后仍须 >= 100 GiB（107,374,182,400 B）。
  * L1 X 基线：X 工作区已用 + 本次申请 <= 50 GB（50,000,000,000 B，十进制）。
  * L2 实验：`--experiment TAG` 只放行“超过基线但未破硬红线”的具名实验；
    调用者必须把实验登记在 docs/STORAGE-LEDGER.md，本工具不代替批准，也不能绕过 L0。

退出码：0 = 可以继续；1 = 规则不允许；2 = 参数/路径错误。
本工具只做只读测量：不创建、不修改、不删除任何文件。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

GIB = 1024 ** 3
GB = 1000 ** 3
FLOOR_BYTES = 100 * GIB
BASELINE_BYTES = 50 * GB
WARN_HEADROOM_BYTES = 5 * GIB
FILE_ATTRIBUTE_REPARSE_POINT = 0x400
PROJECT_ROOT = Path(__file__).resolve().parents[1]

_UNITS = {
    "b": 1,
    "kb": 1000,
    "mb": 1000 ** 2,
    "gb": 1000 ** 3,
    "tb": 1000 ** 4,
    "kib": 1024,
    "mib": 1024 ** 2,
    "gib": 1024 ** 3,
    "tib": 1024 ** 4,
}
_SUFFIXES = sorted(_UNITS, key=len, reverse=True)


def parse_size(text: str) -> int:
    """把 '200MB' / '1.5GiB' / '4096' 解析为整数字节数；非法输入抛 ValueError。"""
    if not isinstance(text, str):
        raise ValueError("size must be a string")
    raw = text.strip().replace("_", "").replace(" ", "")
    if not raw:
        raise ValueError("empty size")
    lowered = raw.lower()
    multiplier = 1
    number = raw
    for suffix in _SUFFIXES:
        if lowered.endswith(suffix):
            number = raw[: -len(suffix)]
            multiplier = _UNITS[suffix]
            break
    if not number:
        raise ValueError(f"missing number in size {text!r}")
    try:
        value = Decimal(number)
    except InvalidOperation as exc:
        raise ValueError(f"invalid size {text!r}") from exc
    if not value.is_finite() or value < 0:
        raise ValueError(f"size must be finite and non-negative: {text!r}")
    bytes_ = value * multiplier
    return int(bytes_.to_integral_value(rounding=ROUND_HALF_UP))


def dir_size(root: Path | str) -> int:
    """统计 root 下普通文件的逻辑字节数。

    * 不跟随符号链接 / junction（Windows reparse point）；
    * 硬链接按 (st_dev, st_ino) 只计一次；
    * 不可读的目录/文件被跳过（只读测量，不因个别拒绝访问而崩溃）；
    * root 不存在返回 0。
    """
    root = Path(root)
    if not root.exists():
        return 0
    total = 0
    seen_inodes: set[tuple[int, int]] = set()
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                entries = list(it)
        except OSError:
            continue
        for entry in entries:
            try:
                if entry.is_symlink():
                    continue
                # 注意：Windows 上 DirEntry.stat(follow_symlinks=False) 可能不填
                # st_ino/st_dev（实测为 0），会让硬链接去重失效；必须用 os.lstat。
                st = os.lstat(entry.path)
            except OSError:
                continue
            mode = st.st_mode
            if stat.S_ISDIR(mode):
                attrs = getattr(st, "st_file_attributes", 0)
                if attrs & FILE_ATTRIBUTE_REPARSE_POINT:
                    continue
                stack.append(Path(entry.path))
            elif stat.S_ISREG(mode):
                ino = getattr(st, "st_ino", 0)
                if ino:
                    key = (st.st_dev, ino)
                    if key in seen_inodes:
                        continue
                    seen_inodes.add(key)
                total += st.st_size
    return total


def evaluate(
    *,
    free_bytes: int,
    used_bytes: int,
    need_bytes: int = 0,
    experiment: bool = False,
) -> dict:
    """按协议规则给出预检结论（纯函数，便于测试）。"""
    for name, value in (("free_bytes", free_bytes), ("used_bytes", used_bytes), ("need_bytes", need_bytes)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    experiment = bool(experiment)

    after_free = free_bytes - need_bytes
    projected_used = used_bytes + need_bytes
    headroom_now = free_bytes - FLOOR_BYTES
    projected_headroom = after_free - FLOOR_BYTES
    floor_ok = after_free >= FLOOR_BYTES
    baseline_ok = projected_used <= BASELINE_BYTES
    ok = floor_ok and (baseline_ok or experiment)

    reasons: list[str] = []
    if not floor_ok:
        deficit = FLOOR_BYTES - after_free
        reasons.append(
            "hard floor (L0) breach: D: free after this request would be "
            f"{after_free / GIB:.2f} GiB, below the 100.00 GiB floor by {deficit / GIB:.2f} GiB"
        )
    if not baseline_ok and not experiment:
        reasons.append(
            "X baseline (L1) exceeded: projected X usage "
            f"{projected_used:,} B > {BASELINE_BYTES:,} B (50.00 GB); "
            "use --experiment TAG only for a logged, time-boxed experiment"
        )

    warnings: list[str] = []
    if experiment and not baseline_ok:
        over = projected_used - BASELINE_BYTES
        warnings.append(
            f"experiment mode over baseline: +{over:,} B ({over / GB:.2f} GB); "
            "record it in docs/STORAGE-LEDGER.md (purpose, peak, cleanup plan)"
        )
    if floor_ok and projected_headroom < WARN_HEADROOM_BYTES:
        warnings.append(
            f"low headroom above the 100.00 GiB floor: {projected_headroom / GIB:.2f} GiB after this request"
        )

    return {
        "ok": ok,
        "floor_ok": floor_ok,
        "baseline_ok": baseline_ok,
        "over_baseline": not baseline_ok,
        "experiment": experiment,
        "free_bytes": free_bytes,
        "need_bytes": need_bytes,
        "projected_free_bytes": after_free,
        "headroom_bytes": headroom_now,
        "projected_headroom_bytes": projected_headroom,
        "used_bytes": used_bytes,
        "projected_used_bytes": projected_used,
        "quota_bytes": BASELINE_BYTES,
        "floor_bytes": FLOOR_BYTES,
        "reasons": reasons,
        "warnings": warnings,
    }


def _gib(n: int) -> str:
    return f"{n / GIB:.2f} GiB"


def _gb(n: int) -> str:
    return f"{n / GB:.2f} GB"


def render(result: dict, *, experiment_tag: str | None = None) -> str:
    lines = [
        f"X disk guard | root {result['root']} | drive {result['drive']}",
        f"  D: free now        : {_gib(result['free_bytes'])}",
        f"  hard floor (L0)    : {_gib(result['floor_bytes'])}  (must remain free)",
        f"  headroom now       : {_gib(result['headroom_bytes'])} above floor",
        f"  X used now         : {_gib(result['used_bytes'])} ({result['used_bytes']:,} B)",
        f"  X baseline (L1)    : {_gb(result['quota_bytes'])}  ({_gib(result['quota_bytes'])})",
        f"  request            : {_gib(result['need_bytes'])}",
        f"  projected D: free  : {_gib(result['projected_free_bytes'])}",
        f"  projected X usage  : {_gib(result['projected_used_bytes'])} ({result['projected_used_bytes']:,} B)",
    ]
    if experiment_tag:
        lines.append(f"  experiment         : {experiment_tag} (over-baseline flag; never bypasses L0)")
    for warning in result.get("warnings", []):
        lines.append(f"  WARN: {warning}")
    lines.append(f"  verdict            : {'OK' if result['ok'] else 'BLOCKED'}")
    for reason in result.get("reasons", []):
        lines.append(f"  reason: {reason}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="xdisk",
        description="X disk guard: D: >= 100 GiB hard floor and X <= 50 GB baseline (read-only).",
    )
    parser.add_argument("--root", default=str(PROJECT_ROOT), help="X workspace to measure (default: this repo)")
    parser.add_argument("--drive", default=None, help="drive or mount to measure (default: root's drive)")
    parser.add_argument("--need", default="0", help="bytes needed by this action, e.g. 200MB or 1.5GiB")
    parser.add_argument("--experiment", metavar="TAG", default=None, help="named experiment allowed over baseline (not over floor)")
    parser.add_argument("--json", action="store_true", dest="as_json", help="machine-readable JSON output")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        parser.error(f"--root is not a directory: {root}")
    try:
        need_bytes = parse_size(args.need)
    except ValueError as exc:
        parser.error(f"invalid --need: {exc}")
    experiment_tag = args.experiment.strip() if args.experiment is not None else None
    if args.experiment is not None and not experiment_tag:
        parser.error("--experiment requires a non-empty TAG")

    drive = args.drive or root.anchor
    try:
        usage = shutil.disk_usage(drive)
    except OSError as exc:
        parser.error(f"cannot read disk usage for {drive!r}: {exc}")

    result = evaluate(
        free_bytes=int(usage.free),
        used_bytes=dir_size(root),
        need_bytes=need_bytes,
        experiment=bool(experiment_tag),
    )
    output = {
        "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "root": str(root),
        "drive": str(drive),
        "experiment_tag": experiment_tag,
        **result,
    }
    if args.as_json:
        print(json.dumps(output, ensure_ascii=False, indent=2))
    else:
        print(render(output, experiment_tag=experiment_tag))
    return 0 if output["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
