"""Differential regression for the native ``json.valid(str) -> bool`` slice.

CPython's standard-library ``json`` is used here only as a test oracle.
The compiled X probe must run alone and emit one Boolean per input line.
The generator is deterministic; generated inputs stay on one physical line
(raw LF/CR data and literal U+2028/2029 are out of scope for this line probe).
"""
from __future__ import annotations

import json
import os
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"D:\office\X")
TMP = ROOT / ".tmp" / "json-valid-fuzz"
PY = r"D:\Dev\Python\python.exe"
random.seed(202612281622)


def oracle(text: str) -> bool:
    def reject_constant(value: str):
        raise ValueError(value)

    try:
        json.loads(text, parse_constant=reject_constant)
        return True
    except (json.JSONDecodeError, ValueError):
        return False


def value(depth: int = 0):
    if depth >= 3:
        kinds = ["null", "bool", "int", "float", "str"]
    else:
        kinds = ["null", "bool", "int", "float", "str", "list", "obj"]
    kind = random.choice(kinds)
    if kind == "null":
        return None
    if kind == "bool":
        return random.choice([True, False])
    if kind == "int":
        return random.choice([0, -0, 1, -1, 10**random.randint(0, 40), -10 ** random.randint(0, 20)])
    if kind == "float":
        return random.choice([0.0, -0.0, 1e-7, 1e20, -2.5e-3, 3.141592653589793])
    if kind == "str":
        alphabet = "abcXYZ019 \\\"/\b\f\n\r\t\x00\x01\x1f\u4f60\u597d\U0001f642"
        return "".join(random.choice(alphabet) for _ in range(random.randrange(0, 18)))
    if kind == "list":
        return [value(depth + 1) for _ in range(random.randrange(0, 6))]
    return {
        "".join(random.choice("abcXYZ019\u4f60\u597d") for _ in range(random.randrange(1, 8))): value(depth + 1)
        for _ in range(random.randrange(0, 6))
    }


def rendering() -> str:
    text = json.dumps(value(), ensure_ascii=random.choice([True, False]), separators=random.choice([(",", ":"), (", ", ": ")]))
    ws = random.choice(["", " ", "\t", " \t "])
    return ws + text + ws


valid = [rendering() for _ in range(900)]


def mutate(text: str) -> str:
    choice = random.randrange(6)
    if not text:
        return random.choice([" ", "[", "\"", "0", "n"])
    index = random.randrange(len(text))
    replace = random.choice(list('[]{}",:0123456789.eE+-tfnul \\/\t\x00\x1f\u4f60'))
    if choice == 0:
        return text[:index] + text[index + 1 :]
    if choice == 1:
        return text[:index] + replace + text[index:]
    if choice == 2:
        return text[:index] + replace + text[index + 1 :]
    if choice == 3:
        return text[:index]
    if choice == 4:
        return text + random.choice(["x", "0", ",", "]", "}", "\x00", " 1"])
    return text[:index] + text[index:]


invalid = [mutate(random.choice(valid)) for _ in range(2200)]
invalid += [
    "",
    " ",
    "01",
    "-01",
    "1.",
    ".1",
    "+1",
    "1e",
    "1e+",
    "1e-",
    "00",
    "\ufeffnull",
    "NaN",
    "Infinity",
    "-Infinity",
    "tru",
    "True",
    "null false",
    "\"\\x00\"",
    "\"\\u12g4\"",
    "\"\\u123\"",
    "\"a\tb\"",
    "\"a\x00b\"",
    "[1,]",
    "{\"a\":1,}",
    "{\"a\" 1}",
    "{1:2}",
    "[1 2]",
]
cases: list[str] = valid + invalid
random.shuffle(cases)
# scunif() returns one text line. All generated cases must stay on one line.
assert all("\n" not in s and "\r" not in s for s in cases)
TMP.mkdir(parents=True, exist_ok=True)
source = TMP / "probe.x"
exe = TMP / "probe.exe"
source.write_text(f"## json.valid differential probe (for is inclusive)\ns = \"\"\nfor i in {len(cases) - 1}:\n    s = scunif()\n    printif(json.valid(s))\n", encoding="utf-8")
build = subprocess.run([PY, "-B", "-X", "utf8", "-m", "xlang", "build", str(source), "-o", str(exe)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
if build.returncode != 0:
    print("BUILD FAILED", build.returncode, build.stdout, build.stderr)
    sys.exit(1)
run = subprocess.run([str(exe)], input="\n".join(cases) + "\n", capture_output=True, text=True, encoding="utf-8")
if run.returncode != 0:
    print("RUN FAILED", run.returncode, run.stderr[:2000])
    sys.exit(1)
actual = run.stdout.splitlines()
print(f"cases={len(cases)} outputs={len(actual)} stderr_bytes={len(run.stderr.encode('utf-8'))}")
mismatch = []
for index, (s, got) in enumerate(zip(cases, actual)):
    expected = oracle(s)
    if got != str(expected):
        mismatch.append((index, s, expected, got))
if len(actual) != len(cases):
    mismatch.append(("LENGTH", len(actual), len(cases)))
print(f"mismatches={len(mismatch)}")
for item in mismatch[:20]:
    print(repr(item)[:1200])
sys.exit(1 if mismatch else 0)
