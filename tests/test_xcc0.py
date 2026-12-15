"""xcc0 种子编译器 S0 的回归：自有前端/类型/IR、真实原生 exe、负向诊断。"""

from __future__ import annotations

import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import xcc0  # noqa: E402


class TempCase(unittest.TestCase):
    def setUp(self) -> None:
        base = ROOT / ".testtmp"
        base.mkdir(parents=True, exist_ok=True)
        self.tmp = base / f"xcc0-{uuid.uuid4().hex}"
        self.tmp.mkdir(parents=True, exist_ok=False)

    def tearDown(self) -> None:
        target = self.tmp.resolve()
        allowed = (ROOT / ".testtmp").resolve()
        if not target.is_relative_to(allowed) or target == allowed:
            raise AssertionError(f"refuse to clean outside .testtmp: {target}")
        shutil.rmtree(target, ignore_errors=True)

    def artifact(self, stem: str) -> tuple[Path, Path]:
        return self.tmp / f"{stem}.x", self.tmp / f"{stem}.exe"

    def build_and_run(self, stem: str, source: str) -> subprocess.CompletedProcess[bytes]:
        src, exe = self.artifact(stem)
        src.write_text(source, encoding="utf-8")
        xcc0.build_file(src, exe)
        return subprocess.run([str(exe)], capture_output=True, timeout=10)


class FrontEndTests(TempCase):
    def test_mode_header_required_and_headless_reserved(self) -> None:
        for bad, code in ((("int main() { return 0; }"), "XCC1001"),
                          ("#x unknown\nint main() { return 0; }\n", "XCC1001"),
                          ("#x headless\nint main() { return 0; }\n", "XCC1002")):
            with self.subTest(code=code, bad=bad):
                with self.assertRaises(xcc0.XccError) as cm:
                    xcc0.compile_to_ir(bad)
                self.assertEqual(cm.exception.code, code)
        ir = xcc0.compile_to_ir("\n#x headed  \nint main() { return 0; }\n")
        self.assertTrue(ir.instructions)

    def test_lexer_and_parser_report_positions(self) -> None:
        bad = '#x headed\nint main() {\n    int x = "unterminated;\n}\n'
        with self.assertRaises(xcc0.XccError) as cm:
            xcc0.compile_to_ir(bad)
        self.assertEqual((cm.exception.code, cm.exception.line, cm.exception.col),
                         ("XCC1005", 3, 13))
        with self.assertRaises(xcc0.XccError) as cm:
            xcc0.compile_to_ir("#x headed\nint main( { return 0; }\n")
        self.assertEqual(cm.exception.code, "XCC2000")
        self.assertEqual((cm.exception.line, cm.exception.col), (2, 11))

    def test_type_errors_are_stable_diagnostics(self) -> None:
        cases = [
            ("int main() { return missing; }", "XCC3001"),
            ("int main() { int x = \"no\"; return 0; }", "XCC3003"),
            ("int main() { while (\"no\") return 0; }", "XCC3003"),
            ("int main() { int x = 1; int x = 2; return 0; }", "XCC3002"),
            ("int main() { return 2147483648; }", "XCC3007"),
            ("int main() { return 0; } int other() { return 1; }", "XCC3005"),
            ("float main() { return 0; }", "XCC2005"),
        ]
        for source, code in cases:
            with self.subTest(code=code, source=source):
                with self.assertRaises(xcc0.XccError) as cm:
                    xcc0.compile_to_ir("#x headed\n" + source + "\n")
                self.assertEqual(cm.exception.code, code)
                self.assertIsNotNone(cm.exception.line)
                self.assertIsNotNone(cm.exception.col)

    def test_ir_is_linear_typed_and_keeps_formal_names(self) -> None:
        source = """#x headed
int main() {
    int remaining = 3;
    while (remaining > 0) {
        remaining = remaining - 1;
    }
    return 0;
}
"""
        ir = xcc0.compile_to_ir(source)
        self.assertEqual(ir.variables, ("remaining",))
        ops = [i.op for i in ir.instructions]
        for expected in ("const", "store_var", "load_var", "label",
                         "jump_if_zero", "jump", "binary", "return"):
            self.assertIn(expected, ops)
        labels = {i.args[0] for i in ir.instructions if i.op == "label"}
        self.assertTrue(any(name.startswith("while_start_") for name in labels))
        self.assertTrue(any(name.startswith("while_end_") for name in labels))
        asm = xcc0.compile_to_asm(source)
        self.assertIn("call *__imp_ExitProcess(%rip)", asm)
        self.assertIn("xcc_print_int:", asm)

    def test_rejects_output_outside_x_workspace(self) -> None:
        src, _ = self.artifact("outside")
        src.write_text("#x headed\nint main() { return 0; }\n", encoding="utf-8")
        with self.assertRaises(xcc0.XccError) as cm:
            xcc0.build_file(src, Path(r"C:\xAster-forbidden-test.exe"))
        self.assertEqual(cm.exception.code, "XCC5003")
        self.assertFalse(Path(r"C:\xAster-forbidden-test.exe").exists())


class NativeXcc0Tests(TempCase):
    def test_self_generated_native_exe_prints_60_and_exits_7(self) -> None:
        source = """#x headed
// own frontend -> IR -> x86-64 -> system as/ld -> real PE
int main() {
    int i = 3;
    int total = 0;
    while (i > 0) {
        total = total + i * 10;
        i = i - 1;
    }
    printif("X native: ");
    printif(total);
    printif("\\n");
    return 7;
}
"""
        result = self.build_and_run("native_loop", source)
        self.assertEqual(result.returncode, 7)
        self.assertEqual(result.stdout, b"X native: 60\n")
        exe = self.tmp / "native_loop.exe"
        head = exe.read_bytes()[:2]
        self.assertEqual(head, b"MZ")
        self.assertGreater(exe.stat().st_size, 4000)

    def test_if_elif_else_precedence_negation_and_int_min(self) -> None:
        source = """#x headed
int main() {
    int x = 2;
    if (x == 1) printif("A");
    elif (x == 2 && !(x > 3)) printif("B");
    else printif("C");
    printif("\\n");
    printif(2 + 3 * 4);
    printif(" ");
    printif((2 + 3) * 4);
    printif(" ");
    printif(-2147483647 - 1);
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("native_flow", source)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"B\n14 20 -2147483648\n")

    def test_cli_build_and_source_error(self) -> None:
        good_src, good_exe = self.artifact("cli_good")
        good_src.write_text('#x headed\nint main() { printif("ok\\n"); return 0; }\n', encoding="utf-8")
        ok = subprocess.run([sys.executable, "-B", str(ROOT / "xcc0.py"), "build",
                             str(good_src), "-o", str(good_exe)],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("self lexer/parser/typechecker/IR/codegen", ok.stdout)
        ran = subprocess.run([str(good_exe)], capture_output=True)
        self.assertEqual((ran.returncode, ran.stdout), (0, b"ok\n"))

        bad_src, bad_exe = self.artifact("cli_bad")
        bad_src.write_text('#x headed\nint main() { return nope; }\n', encoding="utf-8")
        bad = subprocess.run([sys.executable, "-B", str(ROOT / "xcc0.py"), "build",
                              str(bad_src), "-o", str(bad_exe)],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(bad.returncode, 1)
        self.assertIn("XCC3001", bad.stderr)
        self.assertIn("nope", bad.stderr)
        self.assertFalse(bad_exe.exists())


if __name__ == "__main__":
    unittest.main()
