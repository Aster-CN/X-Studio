"""Stage-0 self-hosting environment gate for the current X compiler.

This is an observation harness written in the borrowed Python seed language.
It is not a compiler and does not claim that X is self-hosted.  Each probe is
written in the current X-0.1.3 subset and is checked/built by the default
native x86-64 backend.  The first recorded run (2027-01-01, before the
experimental bootstrap environment patch) was a NO-GO with three rejected
probes.  This updated gate checks the four narrow environment helpers; passing
them is not a full compiler or a self-hosting proof.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xcf.diagnostics import DiagnosticError
from xlang import X_GRAMMAR_GENERATION, __version__
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler


PROBES = (
    {
        "id": "recursive_algorithm_computes",
        "purpose": "control: current X can express and natively run a recursive numeric function",
        "expected": "run",
        "source": (
            "#xiflook<>\n"
            "dif fact(n: int) -> int:\n"
            "    if n <= 1:\n"
            "        ruturn 1\n"
            "    ruturn n * fact(n - 1)\n"
            "printif(fact(6))\n"
        ),
    },
    {
        "id": "string_character_indexing",
        "purpose": "a source lexer needs to read individual characters or bytes",
        "expected": "run",
        "expected_stdout": "97\n",
        "source": (
            "#xiflook<>\n"
            's = "abc"\n'
            "printif(s[0])\n"
        ),
    },
    {
        "id": "integer_list_element_arithmetic",
        "purpose": "a symbol table or instruction buffer needs numeric mutable arrays",
        "expected": "run",
        "expected_stdout": "2\n",
        "source": (
            "#xiflook<>\n"
            "dif plus_one(x: int) -> int:\n"
            "    ruturn x + 1\n"
            "xs = [1, 2, 3]\n"
            "printif(plus_one(int(xs[0])))\n"
        ),
    },
    {
        "id": "source_file_and_binary_output",
        "purpose": "a compiler must read raw source bytes and write raw binary output",
        "expected": "run",
        "expected_stdout": "5\n77\n255\nXY",
        "source": (
            "#xiflook<>\n"
            'path = "selfhost_probe_output.bin"\n'
            "raw = [77, 90, 0, 255, 10]\n"
            "boot_write_bytes(path, raw)\n"
            "bytes = boot_read_bytes(path)\n"
            "printif(len(bytes))\n"
            "printif(int(bytes[0]))\n"
            "printif(int(bytes[3]))\n"
            "boot_write_bytes(path, [88, 89])\n"
            "again = boot_read_bytes(path)\n"
            "boot_write_stdout(again)\n"
        ),
    },
    {
        "id": "raw_byte_list_output",
        "purpose": "printing a list must not be mistaken for serializing binary bytes",
        "expected": "run",
        "source": (
            "#xiflook<>\n"
            "raw = [0, 255, 77, 90]\n"
            "printif(raw)\n"
        ),
    },
)


def _diagnostic_record(exc: DiagnosticError, source_name: str) -> dict:
    span = exc.diagnostic.span
    return {
        "diagnostic": exc.code,
        "message": exc.diagnostic.message,
        "source_line": span.line if span else None,
        "source_column": span.column if span else None,
    }


def _run_one(spec: dict, workdir: Path) -> dict:
    compiler = Compiler(NativeBackend())
    record = {
        "id": spec["id"],
        "purpose": spec["purpose"],
        "expected": spec["expected"],
    }
    try:
        module = compiler.frontend(spec["source"], spec["id"] + ".x")
    except DiagnosticError as exc:
        record.update({"observed": "rejected", **_diagnostic_record(exc, spec["id"])})
        record["expectation_met"] = spec["expected"] == "rejected"
        return record

    record["observed"] = "accepted"
    output = workdir / (spec["id"] + ".exe")
    compiler.build_ir(module, output)
    completed = subprocess.run(
        [str(output)], capture_output=True, timeout=10, check=False, cwd=workdir
    )
    blob = output.read_bytes()
    record.update(
        {
            "backend": compiler.backend.info.name,
            "exe_bytes": len(blob),
            "exe_sha256": hashlib.sha256(blob).hexdigest(),
            "returncode": completed.returncode,
            "stdout_hex": completed.stdout.hex(" "),
            "stdout_utf8": completed.stdout.decode("utf-8", "replace"),
            "stderr_hex": completed.stderr.hex(" "),
        }
    )
    if spec["id"] == "recursive_algorithm_computes":
        record["expectation_met"] = completed.returncode == 0 and completed.stdout == b"720\n"
    elif spec["id"] == "raw_byte_list_output":
        # The four numeric inputs must NOT appear as raw 00 ff 4d 5a bytes.
        record["expectation_met"] = (
            completed.returncode == 0
            and completed.stdout == b"[0, 255, 77, 90]\n"
        )
    elif "expected_stdout" in spec:
        record["expected_stdout_utf8"] = spec["expected_stdout"]
        record["expectation_met"] = (
            completed.returncode == 0
            and completed.stderr == b""
            and completed.stdout == spec["expected_stdout"].encode("utf-8")
        )
        if spec["id"] == "source_file_and_binary_output":
            produced = (workdir / "selfhost_probe_output.bin").read_bytes()
            record["produced_file_hex"] = produced.hex(" ")
            record["expectation_met"] = record["expectation_met"] and produced == b"XY"
    else:
        record["expectation_met"] = False
        record["observed"] = "unexpectedly-accepted"
    return record


def run_probes(workdir: Path | None = None) -> dict:
    target = workdir or (ROOT / ".tmp" / "selfhost-probes")
    target.mkdir(parents=True, exist_ok=True)
    probes = [_run_one(spec, target) for spec in PROBES]
    rejected = [p["id"] for p in probes if p.get("observed") == "rejected"]
    return {
        "schema": "x-selfhost-environment-probe/0.2",
        "kind": "experimental-environment-patch-probe-not-a-compiler",
        "historical_pre_patch_schema": "x-selfhost-feasibility-probe/0.1",
        "historical_pre_patch_verdict": "NO-GO: five probes, three rejected; preserved in the historical evidence JSON",
        "date": datetime.date.today().isoformat(),
        "versions": {
            "x_version": __version__,
            "x_grammar_generation": X_GRAMMAR_GENERATION,
            "verification_backend": "NativeBackend (x86-64 PE writer)",
        },
        "method": "Each probe is compiled by Compiler(NativeBackend()); accepted probes run as native PE with cwd at the probe workdir and raw stdout bytes are recorded.",
        "all_expectations_met": all(p["expectation_met"] for p in probes),
        "verdict": {
            "can_current_x_fully_self_host": False,
            "scope": "four narrow environment helpers passed in the experimental gate; this is not a compiler and does not prove full self-hosting",
            "closed_environment_gaps": [
                "str byte indexing returns an int raw UTF-8 byte (not a Unicode scalar)",
                "int(any) materializes an int-tagged dynamic list element",
                "boot_read_bytes/boot_write_bytes perform raw whole-file I/O",
                "boot_write_stdout writes raw bytes; printif(list) remains formatted text",
            ],
            "remaining_boundary": [
                "the compiler seed and X Studio remain CPython/Tk",
                "the helpers are experimental native-only builtins, not frozen stdlib",
                "these five small probes are not a full X compiler or self-hosting proof",
            ],
        },
        "probes": probes,
        "rejected_ids": rejected,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the JSON report to this file")
    parser.add_argument("--workdir", type=Path, default=None)
    args = parser.parse_args()
    report = run_probes(args.workdir)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.buffer.write(text.encode("utf-8"))
    return 0 if report["all_expectations_met"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
