"""X-0.1.5 first-hand for-loop slice, checked on native and cpp diagnostics.

The initial slice is deliberately the simple closed-range shape from the
definition ledger: ``for i in 最大值:`` starts at zero and includes a
non-negative maximum.  It also records the first-hand body-assignment,
break, and continue rules without claiming all of X-0.1.5 is implemented.
"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest import mock
import uuid

from xcf.diagnostics import DiagnosticError
from xlang.backends.cpp import CppBackend
from xlang.backends.native import NativeBackend
from xlang import dictionary as xd
from xlang import multilang as ml
from xlang.driver import Compiler


ROOT = Path(__file__).resolve().parents[1]
BACKENDS = (NativeBackend, CppBackend)


class ForLoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("for-loop-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def build(self, backend, name: str, source: str) -> Path:
        exe = self.tmp / f"{name}.exe"
        module = Compiler().frontend(source, f"<{name}>")
        Compiler(backend).build_ir(module, exe)
        return exe

    def assert_lines(self, name: str, source: str, expected: list[str]) -> None:
        for backend_cls in BACKENDS:
            backend = backend_cls()
            with self.subTest(backend=backend.info.name):
                result = subprocess.run(
                    [str(self.build(backend, name, source))],
                    capture_output=True, timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
                self.assertEqual(result.stderr, b"")
                self.assertEqual(result.stdout.decode("utf-8").splitlines(), expected)

    def test_first_hand_body_increment_sequence_and_final_value(self) -> None:
        source = (
            "#xiflook<>\n"
            "for i in 4:\n"
            "    printif(i)\n"
            "    i = i + 1\n"
            "printif(i)\n"
        )
        self.assert_lines("first-hand", source, ["0", "2", "4", "5"])

    def test_normal_completion_negative_skip_reuse_and_bound_evaluated_once(self) -> None:
        source = (
            "i = 99\n"
            "for i in 3:\n"
            "    printif(i)\n"
            "printif(i)\n"
            "for j in -7:\n"
            "    printif(999)\n"
            "printif(j)\n"
            "n = 2\n"
            "for k in n + 1:\n"
            "    printif(k)\n"
            "    n = 0\n"
            "printif(n)\n"
        )
        self.assert_lines(
            "bounds", source,
            ["0", "1", "2", "3", "4", "0", "0", "1", "2", "3", "0"],
        )

    def test_body_assignment_above_max_ends_immediately_and_skips_step(self) -> None:
        source = (
            "for i in 8:\n"
            "    printif(i)\n"
            "    if i == 0:\n"
            "        i = 7\n"
            "printif(i)\n"
            "for k in 10:\n"
            "    printif(k)\n"
            "    k = 50\n"
            "    printif(999)\n"
            "printif(k)\n"
        )
        self.assert_lines("assign", source, ["0", "8", "9", "0", "50"])

    def test_body_may_decrease_its_binder_and_step_still_adds_one(self) -> None:
        source = (
            "seen = 0\n"
            "for i in 6:\n"
            "    printif(i)\n"
            "    if i == 4:\n"
            "        if seen == 0:\n"
            "            seen = 1\n"
            "            i = 1\n"
            "printif(i)\n"
        )
        self.assert_lines(
            "decrease", source, ["0", "1", "2", "3", "4", "2", "3", "4", "5", "6", "7"]
        )

    def test_break_continue_scope_for_loops_and_while(self) -> None:
        source = (
            "for i in 5:\n"
            "    if i == 1:\n"
            "        continue\n"
            "    if i == 4:\n"
            "        break\n"
            "    printif(i)\n"
            "printif(i)\n"
            "j = 0\n"
            "while j < 7:\n"
            "    j = j + 1\n"
            "    if j == 2:\n"
            "        continue\n"
            "    if j == 5:\n"
            "        break\n"
            "    printif(j)\n"
            "printif(j)\n"
            "for a in 2:\n"
            "    for b in 3:\n"
            "        if b == 1:\n"
            "            continue\n"
            "        if a == 1:\n"
            "            if b == 2:\n"
            "                break\n"
            "        printif(a * 10 + b)\n"
            "    printif(a + 100)\n"
        )
        self.assert_lines(
            "flow", source,
            ["0", "2", "3", "4", "1", "3", "4", "5",
             "0", "2", "3", "100", "10", "101", "20", "22", "23", "102"],
        )

    def test_for_inside_returning_function_and_return_analysis(self) -> None:
        good = (
            "dif fact(n: int) -> int:\n"
            "    result = 1\n"
            "    for i in n:\n"
            "        result = result * (i + 1)\n"
            "    ruturn result\n"
            "printif(fact(4))\n"
        )
        self.assert_lines("factorial", good, ["120"])
        bad_sources = (
            "dif f(n: int) -> int:\n"
            "    for i in n:\n"
            "        ruturn 1\n",
            "dif f(x: int) -> int:\n"
            "    while 1 == 1:\n"
            "        break\n"
            "        ruturn 1\n",
            "dif f(x: int) -> int:\n"
            "    while 1 == 1:\n"
            "        if 1 == 1:\n"
            "            break\n"
            "        ruturn 1\n",
        )
        for source in bad_sources:
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source)
            self.assertEqual(caught.exception.code, "XV3401")

    def test_static_errors_and_ir_shape(self) -> None:
        cases = (
            ('for i in "x":\n    printif(i)\n', "XV3305"),
            ('i = "x"\nfor i in 3:\n    printif(i)\n', "XV3302"),
            ("break\n", "XV3303"),
            ("continue\n", "XV3304"),
            ("dif f(x: int) -> int:\n    break\n    ruturn 1\n", "XV3303"),
        )
        for source, code in cases:
            with self.subTest(source=source), self.assertRaises(DiagnosticError) as caught:
                Compiler().frontend(source)
            self.assertEqual(caught.exception.code, code)
        module = Compiler().frontend(
            "for i in 2:\n    if i == 1:\n        continue\n    printif(i)\n"
        )
        obj = json.loads(module.to_json())
        loop = obj["statements"][0]
        self.assertEqual(loop["kind"], "ir.for")
        self.assertEqual(loop["variable"], "i")
        self.assertEqual(loop["limit"]["kind"], "ir.int")
        self.assertEqual(
            loop["body"][0]["branches"][0]["body"][0]["kind"], "ir.continue"
        )

    def test_native_build_of_loops_uses_no_host_compiler_or_interpreter(self) -> None:
        source = (
            "#xiflook<>\n"
            "total = 0\n"
            "for i in 4:\n"
            "    total = total + i\n"
            "printif(total)\n"
            "if total == 6:\n"
            "    for j in 10:\n"
            "        continue\n"
        )
        with mock.patch("subprocess.Popen", side_effect=AssertionError("Popen")), \
             mock.patch("subprocess.run", side_effect=AssertionError("run")), \
             mock.patch("os.system", side_effect=AssertionError("system")):
            exe = self.build(NativeBackend(), "loops-isolated", source)
        result = subprocess.run([str(exe)], capture_output=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stdout, b"10\n")

    def test_dictionary_and_completion_publish_only_the_implemented_loop_slice(self) -> None:
        entry = xd.find_entry("for")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertTrue(Compiler().frontend(entry.example).statements)
        self.assertEqual(xd.search_entries("for")[0].key, "for")
        for word in ("for", "break", "continue"):
            self.assertIn(word, ml.completion_candidates(ml.X, word[:-1]))
        astdio = xd.find_entry("astdio.xh")
        assert astdio is not None
        self.assertIn("默认原生实测17项", astdio.tagline)
        self.assertIn("for", astdio.summary)
        self.assertNotIn("for（循环）· list", "\n".join(astdio.syntax))
        planned = xd.find_entry("planned")
        assert planned is not None
        self.assertIn("已实现：逻辑运算（有头 && || !；无头 and or not），bool 操作数、短路求值", "\n".join(planned.syntax))
        self.assertIn("未实现：切片、所有权释放、循环自引用保护及完整容器生态", "\n".join(planned.syntax))
        self.assertIn("X-0.1.5 前瞻切片已实测：list 字面量、索引/赋值、append、str/list 显示", "\n".join(planned.syntax))


if __name__ == "__main__":
    unittest.main()
