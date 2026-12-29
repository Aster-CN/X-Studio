"""Own native x64 cyclic arithmetic for the closed ``int`` / ``loint`` domains.

The language definition in 定义填空录 §52–§59 and §72 makes ordinary
``+``, ``-``, ``*`` and unary ``-`` closed on ``[-L, +L]`` by taking the
canonical residue modulo ``2*L + 1``.  These are the first differential
execution checks against a Python oracle; division and remainder stay checked.
"""
from __future__ import annotations

from pathlib import Path
import random
import shutil
import subprocess
import unittest
import uuid

from xlang.backends.native import NativeBackend
from xlang.driver import Compiler, compile_file


ROOT = Path(__file__).resolve().parents[1]


class NativeCyclicArithmeticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("native-cyclic-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, name: str, source: str) -> Path:
        path = self.tmp / f"{name}.x"
        path.write_text("#xiflook<>\n" + source, encoding="utf-8", newline="\n")
        exe = self.tmp / f"{name}.exe"
        self.compiler.build_ir(compile_file(str(path)), exe)
        return exe

    def run_source(self, name: str, source: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [str(self.build(name, source))], capture_output=True, timeout=30
        )

    @staticmethod
    def oracle(limit: int, a: int, b: int, op: str) -> int:
        if op == "+":
            value = a + b
        elif op == "-":
            value = a - b
        else:
            value = a * b
        modulus = 2 * limit + 1
        return (value + limit) % modulus - limit

    def differential(
        self, kind: str, limit: int, boundaries: list[int], seed: int
    ) -> None:
        rng = random.Random(seed)
        pairs = [(a, b) for a in boundaries for b in boundaries]
        pairs += [
            (rng.randint(-limit, limit), rng.randint(-limit, limit))
            for _ in range(90)
        ]
        source: list[str] = []
        expected: list[str] = []
        for a, b in pairs:
            for op in ("+", "-", "*"):
                source.extend(
                    (
                        f"a = {kind}({a})",
                        f"b = {kind}({b})",
                        f"printif(a {op} b)",
                    )
                )
                expected.append(str(self.oracle(limit, a, b, op)))
        for value in boundaries + [rng.randint(-limit, limit) for _ in range(90)]:
            source.extend((f"a = {kind}({value})", "printif(-a)"))
            expected.append(str(self.oracle(limit, -value, 0, "+")))
        result = self.run_source(kind + "-differential", "\n".join(source) + "\n")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("ascii").splitlines(), expected)

    def test_int_boundary_and_random_matrix_matches_modular_oracle(self) -> None:
        limit = 2 ** 32
        boundaries = [
            -limit, -limit + 1, -limit + 2, -3, -2, -1,
            0, 1, 2, 3, limit - 2, limit - 1, limit,
        ]
        self.differential("int", limit, boundaries, 0x51A7)

    def test_loint_boundary_big_and_random_matrix_matches_modular_oracle(self) -> None:
        limit = 2 ** 64
        boundaries = [
            -limit, -limit + 1, -(1 << 63) - 1, -(1 << 63), -(1 << 63) + 1,
            -3, -2, -1, 0, 1, 2, 3,
            (1 << 63) - 2, (1 << 63) - 1, 1 << 63, (1 << 63) + 1,
            limit - 2, limit - 1, limit,
        ]
        self.differential("loint", limit, boundaries, 0x10A7)

    def test_for_auto_increment_preserves_limit_as_terminal_value(self) -> None:
        limit = 2 ** 32
        result = self.run_source(
            "for-limit",
            "for i in 4294967296:\n"
            "    printif(i)\n"
            "    i = 4294967296\n"
            "printif(i)\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode().splitlines(), ["0", str(limit)])

    def test_variadic_sum_wraps_each_checked_step(self) -> None:
        many = ["1"] * 17
        many[0] = "4294967296"
        many_result = self.oracle(2 ** 32, 2 ** 32, 16, "+")
        result = self.run_source(
            "sum-wrap",
            "dif sum（int/int……）：\n"
            "    sum=a+b+……\n"
            "printif(sum(4294967296, 1))\n"
            "printif(sum(4294967296, 1, 1))\n"
            "printif(sum(" + ",".join(many) + "))\n",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode().splitlines(),
            ["-4294967296", "-4294967295", str(many_result)],
        )
