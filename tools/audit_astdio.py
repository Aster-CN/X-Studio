"""Reproduce the astdio.xh claim audit against real X front end/backends.

The audit is deliberately black-box at the public Compiler boundaries:

* the own front end must accept the source and lower it to xcf-ir/0.2;
* the default native-x64 backend must build and run it with expected output;
* the explicit cpp diagnostic backend is recorded separately for comparison.

The shipped astdio.xh is only a descriptor.  This tool makes the difference
between "the front end knows a name", "the default native backend runs it",
and "the explicit cpp backend runs it" measurable.  It writes generated PE
files only below the repository-local work directory.

Usage (from D:\\office\\X):

    D:\\Dev\\Python\\python.exe -B -X utf8 tools/audit_astdio.py
    D:\\Dev\\Python\\python.exe -B -X utf8 tools/audit_astdio.py --json .tmp/astdio-audit.json

Exit status is 0 only when the descriptor, the observations and the built-in
expectations agree.  A non-zero status is a real audit finding, not a crash.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xcf.diagnostics import BackendError, DiagnosticError  # noqa: E402
from xlang import (  # noqa: E402
    M_COMPATIBILITY_GENERATION,
    X_GRAMMAR_GENERATION,
    X_LANGUAGE_VERSION,
    __version__,
)
from xlang.backends.cpp import CppBackend  # noqa: E402
from xlang.backends.native import NativeBackend  # noqa: E402
from xlang.basiclib import load_library  # noqa: E402
from xlang.driver import Compiler  # noqa: E402


AUDIT_SCHEMA = "astdio-audit/1"

# The 22 names found in Aster's first-hand astdio.xh page and later answers
# about that same file.  rtos is the explicitly registered short spelling of
# rootos.  The original page also lists the then-unavailable andifs.
ASTDIO_SYMBOLS = (
    "printif", "scunif", "ifinput", "str", "dif", "if", "ifs", "elif", "else",
    "while", "int", "loint", "float", "floats", "double",
    "andifs", "for", "list", "afts", "ifos", "rootos", "rtos",
)

# New definitions that are not part of the original astdio.xh export page.
# They are probed to keep the broader "implemented or only defined?" report
# honest, but they do not participate in astdio manifest equality.
EXTRA_DEFINITIONS = (
    "true", "false", "&&", "||", "!", "and", "or", "not", "^//", "json.valid",
    "json.stringify", "json.decode_string", "<==", "==>", "===", "&", "=&=",
)

# name, symbols, source, expected stdout for a passing backend
CASES: tuple[tuple[str, tuple[str, ...], str, str], ...] = (
    (
        "int_arithmetic", ("int", "printif"),
        "printif(2 + 3 * 4)", "14\n",
    ),
    (
        "str_concat", ("str", "printif"),
        'printif("x" + str(3))', "x3\n",
    ),
    (
        "if_elif_else_paths", ("if", "elif", "else", "printif"),
        'if 1 < 2:\n    printif("if")\n'
        'if 2 < 1:\n    printif("bad")\n'
        'elif 2 < 3:\n    printif("elif")\n'
        'else:\n    printif("bad")\n'
        'if 2 < 1:\n    printif("bad")\n'
        'elif 3 < 2:\n    printif("bad")\n'
        'else:\n    printif("else")',
        "if\nelif\nelse\n",
    ),
    (
        "ifs_true_path", ("ifs", "printif"),
        'ifs 1 < 2:\n    printif("ifs-true")', "ifs-true\n",
    ),
    (
        "ifs_else_path", ("ifs", "else", "printif"),
        'ifs 2 < 1:\n    printif("bad")\n'
        'else:\n    printif("ifs-else")',
        "ifs-else\n",
    ),
    (
        "while_loop", ("while", "int", "printif"),
        "i = 0\nwhile i < 3:\n    i = i + 1\nprintif(i)", "3\n",
    ),
    (
        "dif_value_return", ("dif", "int", "printif"),
        "dif add(x: int, y: int) -> int:\n    ruturn x + y\nprintif(add(2, 3))",
        "5\n",
    ),
    (
        "dif_legacy_sum", ("dif", "int", "printif"),
        "dif sum（int/int……）：\n    sum=a+b+……\nprintif(sum(1, 2, 3, 4))\n",
        "10\n",
    ),
    (
        "dif_str_return", ("dif", "int", "str", "ifs", "else", "printif"),
        'dif classify(x: int) -> str:\n    ifs x < 0:\n        ruturn "negative"\n'
        '    else:\n        ruturn "other"\nprintif(classify(-1))\n',
        "negative\n",
    ),
    (
        "loint_value", ("loint", "printif"),
        "printif(loint(1) + loint(2))", "3\n",
    ),
    (
        "float_value", ("float", "printif"),
        "printif(float(1.25) + float(0.5))", "1.75\n",
    ),
    (
        "floats_value", ("floats", "printif"),
        "printif(floats(1.25) + floats(0.5))", "1.75\n",
    ),
    (
        "double_value", ("double", "printif"),
        "printif(double(1.25) + double(0.5))", "1.75\n",
    ),
    (
        "scunif_input", ("scunif",),
        "printif(scunif())", "alpha\n",
    ),
    (
        "ifinput_input", ("ifinput",),
        "printif(ifinput())", "世界\n",
    ),
    (
        "for_loop", ("for", "printif"),
        "total = 0\nfor i in 3:\n    total = total + i\nprintif(total)", "6\n",
    ),
    (
        "list_literal", ("list", "printif"),
        'printif([1, "a"])', '[1, "a"]\n',
    ),
    (
        "andifs_dependency", ("andifs", "printif"),
        'andifs("dependency")\nprintif(1)', "1\n",
    ),
    (
        "afts_pack", ("afts", "printif"),
        'printif(afts("x"))', "",
    ),
    (
        "ifos_input", ("ifos", "printif"),
        'printif(ifos("x"))', "",
    ),
    (
        "rootos_input", ("rootos", "printif"),
        'printif(rootos("x"))', "",
    ),
    (
        "rtos_alias", ("rtos", "printif"),
        'printif(rtos("x"))', "",
    ),
    (
        "true_condition", ("true", "printif"),
        'if true:\n    printif("yes")', "yes\n",
    ),
    (
        "false_literal", ("false", "printif"),
        "printif(false)", "false\n",
    ),
    (
        "logical_and_operator", ("&&", "printif"),
        "#xiflook<>\nprintif((1 < 2) && (2 < 3))", "True\n",
    ),
    (
        "logical_or_operator", ("||", "printif"),
        "#xiflook<>\nprintif(true || ((1 / 0) == 0))",
        "True\n",
    ),
    (
        "logical_not_operator", ("!", "printif"),
        "#xiflook<>\nprintif(!(1 < 2) || false)", "False\n",
    ),
    (
        "logical_and_word", ("and", "printif"),
        "printif((1 < 2) and (2 < 3))", "True\n",
    ),
    (
        "logical_or_word", ("or", "printif"),
        "printif(false or (1 < 2))", "True\n",
    ),
    (
        "logical_not_word", ("not", "printif"),
        "printif(not 1 < 2 or false)", "False\n",
    ),
    (
        "root2_literal", ("^//", "printif"),
        "printif(^//)", "1.41\n",
    ),
    (
        "bool_literal_display", ("true", "false", "str", "printif"),
        "printif(True)\nprintif(false)\nprintif(str(true))\nprintif(str(False))",
        "True\nfalse\n\"true\"\n\"False\"\n",
    ),
    (
        "bool_computed_display", ("true", "false", "str", "printif"),
        "flag = 1 < 2\nprintif(flag)\nprintif(str(flag))\nprintif(2 >= 3)",
        "True\n\"True\"\nFalse\n",
    ),
    (
        "str_of_string_escapes", ("str", "printif"),
        'printif(str("a\\"b\\\\c\\n"))\nprintif(str("x\\ty"))\n'
        's = "a\\"b"\nprintif(str(s))',
        '"a\\"b\\\\c\\n"\n"x\\ty"\n"a\\"b"\n',
    ),
    (
        "json_valid_nested", ("json.valid", "printif"),
        'printif(json.valid("{\\"a\\":[1,true,null],\\"b\\":\\"\\u4f60\\u597d\\"}"))',
        "True\n",
    ),
    (
        "json_invalid_trailing_comma", ("json.valid", "printif"),
        'printif(json.valid("{\\"a\\":1,}"))',
        "False\n",
    ),
    (
        "json_stringify_escapes", ("json.stringify", "printif"),
        'printif(json.stringify("a\\"b\\n中"))',
        '"a\\"b\\n中"\n',
    ),
    (
        "json_stringify_roundtrip", ("json.stringify", "json.valid", "printif"),
        'printif(json.valid(json.stringify("x\\t\\u0000中")))',
        "True\n",
    ),
    (
        "json_decode_string_scalar", ("json.decode_string", "printif"),
        'printif(json.decode_string("\\"hello\\""))',
        "hello\n",
    ),
    (
        "directional_assignment_and_identity", ("<==", "==>", "===", "printif"),
        'value = 0\nvalue <== 1 + 2 * 2\nprintif(value === 5)\n'
        'value + 3 ==> value\nprintif(value)\n',
        "True\n8\n",
    ),
    (
        "link_ampersand_two_operands", ("&",),
        "1&2\n",
        "1，2\n",
    ),
    (
        "link_equals_ampersand_equals_two_operands", ("=&=",),
        "1 =&= 2\n",
        "1，2\n",
    ),
)


def _error(exc: BaseException) -> dict[str, Any]:
    result: dict[str, Any] = {
        "type": type(exc).__name__,
        "message": str(exc),
    }
    code = getattr(exc, "code", None)
    if isinstance(code, str):
        result["code"] = code
    if isinstance(exc, DiagnosticError):
        result["message"] = exc.diagnostic.message
    return result


CASE_INPUT: dict[str, bytes] = {
    "scunif_input": b"alpha\r\n",
    "ifinput_input": "世界\n".encode("utf-8"),
}


def _run_program(path: Path, workdir: Path, input_data: bytes = b"") -> dict[str, Any]:
    try:
        proc = subprocess.run(
            [str(path)], cwd=str(workdir), input=input_data, capture_output=True,
            timeout=12, check=False,
        )
    except Exception as exc:  # an audit must record, not hide, unexpected failures
        return {"state": "run_failed", "error": _error(exc)}
    return {
        "state": "ran",
        "exit_code": proc.returncode,
        "stdout": proc.stdout.decode("utf-8", "replace"),
        "stderr": proc.stderr.decode("utf-8", "replace"),
    }


def _attempt_backend(
    backend: object, module: object, name: str, case_id: str, workdir: Path,
    expected: str, input_data: bytes = b"",
) -> dict[str, Any]:
    # A fresh backend instance per case avoids state leaking across programs.
    compiler = Compiler(backend)  # type: ignore[arg-type]
    output = workdir / f"{case_id}-{name}.exe"
    try:
        built = compiler.build_ir(module, output)  # type: ignore[arg-type]
    except BackendError as exc:
        return {"state": "unsupported", "error": _error(exc)}
    except Exception as exc:
        return {"state": "build_failed", "error": _error(exc)}
    run = _run_program(Path(built), workdir, input_data)
    if run.get("state") == "ran":
        run["matches_expected"] = (
            run["exit_code"] == 0 and run["stdout"] == expected and run["stderr"] == ""
        )
        run["state"] = "passed" if run["matches_expected"] else "mismatch"
    return {"artifact_bytes": Path(built).stat().st_size, **run}


def audit(workdir: Path) -> dict[str, Any]:
    workdir = workdir.resolve()
    workdir.mkdir(parents=True, exist_ok=True)
    lib = load_library("astdio.xh")
    raw_manifest = json.loads(lib.path.read_text(encoding="utf-8"))
    front = Compiler()
    by_symbol: dict[str, list[dict[str, Any]]] = {
        name: [] for name in (*ASTDIO_SYMBOLS, *EXTRA_DEFINITIONS)
    }
    records: list[dict[str, Any]] = []
    for case_id, symbols, source, expected in CASES:
        record: dict[str, Any] = {
            "id": case_id,
            "symbols": list(symbols),
            "source": source,
            "expected_stdout": expected,
        }
        if case_id in CASE_INPUT:
            record["stdin_utf8"] = CASE_INPUT[case_id].decode("utf-8")
        try:
            module = front.frontend(source, f"<audit:{case_id}>")
        except Exception as exc:
            record["frontend"] = {"state": "rejected", "error": _error(exc)}
            for name in symbols:
                by_symbol[name].append(record)
            records.append(record)
            continue
        record["frontend"] = {"state": "accepted", "mode": module.mode}
        record["backends"] = {
            "native-x64": _attempt_backend(
                NativeBackend(), module, "native", case_id, workdir, expected,
                CASE_INPUT.get(case_id, b""),
            ),
            "cpp": _attempt_backend(
                CppBackend(), module, "cpp", case_id, workdir, expected,
                CASE_INPUT.get(case_id, b""),
            ),
        }
        for name in symbols:
            by_symbol[name].append(record)
        records.append(record)

    statuses: dict[str, str] = {}
    for name, records_for_symbol in by_symbol.items():
        if any(
            r.get("backends", {}).get("native-x64", {}).get("state") == "passed"
            for r in records_for_symbol
        ):
            statuses[name] = "native_verified"
        elif any(
            r.get("backends", {}).get("cpp", {}).get("state") == "passed"
            for r in records_for_symbol
        ):
            statuses[name] = "cpp_backend_only"
        elif any(r["frontend"]["state"] == "accepted" for r in records_for_symbol):
            statuses[name] = "frontend_only"
        else:
            statuses[name] = "not_implemented"

    def names_with(status: str, symbols: tuple[str, ...]) -> list[str]:
        return [name for name in symbols if statuses.get(name) == status]

    observed = {
        "native_verified": names_with("native_verified", ASTDIO_SYMBOLS),
        "cpp_backend_only": names_with("cpp_backend_only", ASTDIO_SYMBOLS),
        "frontend_only": names_with("frontend_only", ASTDIO_SYMBOLS),
        "not_implemented": names_with("not_implemented", ASTDIO_SYMBOLS),
        "extra_definitions": {
            name: statuses[name] for name in EXTRA_DEFINITIONS
        },
    }

    expected_native = names_with("native_verified", ASTDIO_SYMBOLS)
    # ``statuses`` gives a single preferred verdict per symbol (native wins).
    # Availability on the explicit cpp backend must instead be measured from
    # that backend's own runs: a native slice such as list may be absent there.
    expected_cpp = [
        name for name in ASTDIO_SYMBOLS
        if any(
            r.get("backends", {}).get("cpp", {}).get("state") == "passed"
            for r in by_symbol[name]
        )
    ]
    expected_declared = names_with("not_implemented", ASTDIO_SYMBOLS)
    claimed = {
        "exports": raw_manifest.get("exports", []),
        "cpp_backend_exports": raw_manifest.get("cpp_backend_exports", []),
        "declared_only": raw_manifest.get("declared_only", []),
    }
    mismatches: list[str] = []
    if set(claimed["exports"]) != set(expected_native):
        mismatches.append("exports != native_verified")
    if set(claimed.get("cpp_backend_exports", [])) != set(expected_cpp):
        mismatches.append("cpp_backend_exports != native_verified + cpp_backend_only")
    if set(claimed["declared_only"]) != set(expected_declared):
        mismatches.append("declared_only != not_implemented")
    if (raw_manifest.get("exports") or []) != expected_native:
        mismatches.append("exports order differs from audit order")
    if "cpp_backend_exports" in raw_manifest and claimed["cpp_backend_exports"] != expected_cpp:
        mismatches.append("cpp_backend_exports order differs from audit order")
    if raw_manifest.get("declared_only") != expected_declared:
        mismatches.append("declared_only order differs from audit order")

    return {
        "schema": AUDIT_SCHEMA,
        "audit_date": "2026-12-28",
        "versions": {
            "software": __version__,
            "language": X_LANGUAGE_VERSION,
            "grammar": X_GRAMMAR_GENERATION,
            "compatibility": M_COMPATIBILITY_GENERATION,
            "ir": "xcf-ir/0.2",
        },
        "library": {
            "name": lib.name,
            "generation": lib.generation,
            "kind": raw_manifest.get("kind"),
            "status": raw_manifest.get("status"),
        },
        "method": (
            "Compiler.frontend must accept, build with a fresh backend, run exit0 and "
            "match expected stdout with empty stderr. default native-x64 and explicit "
            "cpp are recorded separately; front-end acceptance alone is never availability."
        ),
        "cases": records,
        "observed": observed,
        "manifest_claims": claimed,
        "manifest_check": {"passed": not mismatches, "mismatches": mismatches},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--workdir", type=Path, default=ROOT / ".tmp" / "astdio-audit",
        help="repository-local directory for probe sources/executables",
    )
    parser.add_argument("--json", type=Path, help="optional JSON report path")
    args = parser.parse_args(argv)
    report = audit(args.workdir)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.write(text)
    return 0 if report["manifest_check"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
