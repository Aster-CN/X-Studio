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
            ("int other() { return 1; }", "XCC3005"),
            ("int f() { return 1; } int f() { return 2; } int main() { return 0; }", "XCC3004"),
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


class S1FunctionTests(TempCase):
    def test_multifunction_ir_forward_call_and_call_instruction(self) -> None:
        source = """#x headed
int main() { return later(2); }
int twice(int x) { return x + x; }
int later(int x) { return twice(x) + 1; }
"""
        ir = xcc0.compile_to_ir(source)
        self.assertEqual(tuple(f.name for f in ir.functions), ("main", "twice", "later"))
        self.assertEqual(ir.functions[0].params, ())
        self.assertEqual(ir.functions[1].params, ("x",))
        self.assertEqual(ir.functions[1].variables, ("x",))
        calls = [i.args for i in ir.instructions if i.op == "call"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][1], "later")
        self.assertEqual(len(calls[0][2]), 1)

    def test_s1_diagnostics_for_functions_and_calls(self) -> None:
        cases = [
            ("int main() { return nope(1); }", "XCC3009"),
            ("int f(int a) { return a; } int main() { return f(); }", "XCC3010"),
            ("int f(int a) { return a; } int main() { return f(1, 2); }", "XCC3010"),
            ("int f(int a, int a) { return a; } int main() { return 0; }", "XCC3002"),
            ("int f(int a) { int a = 2; return a; } int main() { return 0; }", "XCC3002"),
            ("int f(int a, int b, int c, int d, int e) { return a; } int main() { return 0; }", "XCC3008"),
            ("int xcc_write(int a) { return a; } int main() { return 0; }", "XCC3011"),
            ("int f() { return 1; } int f() { return 2; } int main() { return 0; }", "XCC3004"),
            ("int main(int x) { return x; }", "XCC3006"),
            ("int f() { return 1; } int main() { f() + 2; return 0; }", "XCC2010"),
            ("int f(int a) { return a; } int main() { return f(\"str\"); }", "XCC3003"),
        ]
        for source, code in cases:
            with self.subTest(code=code, source=source):
                with self.assertRaises(xcc0.XccError) as cm:
                    xcc0.compile_to_ir("#x headed\n" + source + "\n")
                self.assertEqual(cm.exception.code, code)
                self.assertIsNotNone(cm.exception.line)

    def test_forward_call_caller_main_exit_and_ignored_call_statement(self) -> None:
        source = """#x headed
int main() {
    printif(later(10));
    printif("\\n");
    bump(5);
    printif("\\n");
    return later(7);
}
int twice(int x) { return x + x; }
int later(int x) { return twice(x) + 1; }
int bump(int x) { printif(x); return x + 1; }
"""
        result = self.build_and_run("s1_forward", source)
        self.assertEqual(result.stdout, b"21\n5\n")
        self.assertEqual(result.returncode, 15)

    def test_recursive_factorial_power_gcd_in_native_subset(self) -> None:
        source = """#x headed
int factorial(int n) {
    if (n <= 1) return 1;
    return n * factorial(n - 1);
}
int power(int base, int exponent) {
    int result = 1;
    while (exponent > 0) {
        result = result * base;
        exponent = exponent - 1;
    }
    return result;
}
int gcd(int a, int b) {
    while (a != b) {
        if (a > b) a = a - b;
        else b = b - a;
    }
    return a;
}
int main() {
    printif(factorial(6));
    printif(" ");
    printif(power(2, 10));
    printif(" ");
    printif(gcd(84, 30));
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("s1_recursion", source)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"720 1024 6\n")

    def test_four_arguments_left_to_right_and_register_mapping(self) -> None:
        source = """#x headed
int bump(int id) {
    printif(id);
    return id;
}
int combine(int a, int b, int c, int d) {
    return a * 1000 + b * 100 + c * 10 + d;
}
int main() {
    printif(combine(bump(1), bump(2), bump(3), bump(4)));
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("s1_four_args", source)
        self.assertEqual((result.returncode, result.stdout), (0, b"12341234\n"))

    def test_temporaries_and_locals_survive_calls_and_runtime_clobber(self) -> None:
        source = """#x headed
int noisy(int x) {
    printif("!");
    return x * 2;
}
int main() {
    int a = 3;
    int b = 4;
    int c = a * 10 + noisy(b) + a * 100;
    printif(c);
    printif("\\n");
    return c - 338;
}
"""
        result = self.build_and_run("s1_slots", source)
        self.assertEqual((result.returncode, result.stdout), (0, b"!338\n"))

    def test_mutual_recursion_even_odd(self) -> None:
        source = """#x headed
int even(int n) {
    if (n == 0) return 1;
    return odd(n - 1);
}
int odd(int n) {
    if (n == 0) return 0;
    return even(n - 1);
}
int main() {
    printif(even(10));
    printif(odd(10));
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("s1_mutual", source)
        self.assertEqual((result.returncode, result.stdout), (0, b"10\n"))

    def test_checked_in_s1_example_runs_as_documented(self) -> None:
        src = ROOT / "examples" / "xcc0_s1_functions.x"
        exe = self.tmp / "s1_example.exe"
        xcc0.build_file(src, exe)
        ran = subprocess.run([str(exe)], capture_output=True, timeout=10)
        self.assertEqual(ran.returncode, 0)
        self.assertEqual(
            ran.stdout,
            b"fib(10)=55\nfactorial(6)=720\ngcd(84,30)=6\nnested=53\nbump:41\n",
        )


class S2FrontendTests(TempCase):
    """S2: structured loops, jump statements, compound assignment, / and %."""

    def test_for_while_break_continue_increment_and_compound_assignment(self) -> None:
        source = """#x headed
int main() {
    int sum = 0;
    for (int i = 0; i <= 10; i++) {
        if (i % 2 != 0) continue;
        if (i == 10) break;
        sum += i;
    }
    int x = 20;
    x += 5;
    x -= 3;
    x *= 2;
    x /= 4;
    x %= 7;
    x++;
    x--;
    int seen = 0;
    int k = 0;
    while (k < 6) {
        k++;
        if (k % 2 == 0) continue;
        if (k == 5) break;
        seen += k;
    }
    printif(sum);
    printif(":");
    printif(x);
    printif(":");
    printif(seen);
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("s2_loops", source)
        self.assertEqual((result.returncode, result.stdout), (0, b"20:4:4\n"))

    def test_signed_division_and_remainder_truncate_toward_zero(self) -> None:
        source = """#x headed
int main() {
    printif(-7 / 2);
    printif(" ");
    printif(7 / -2);
    printif(" ");
    printif(-7 / -2);
    printif(" ");
    printif(-7 % 2);
    printif(" ");
    printif(7 % -2);
    printif(" ");
    printif(-7 % -2);
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("s2_divmod", source)
        self.assertEqual((result.returncode, result.stdout), (0, b"-3 -3 3 -1 1 -1\n"))

    def test_omitted_for_clauses_nested_loops_and_continue_targets(self) -> None:
        source = """#x headed
int main() {
    int i = 0;
    int hits = 0;
    int sum = 0;
    for (;;) {
        i++;
        if (i < 3) continue;
        for (int j = 0; j < 5; j++) {
            if (j == 1) continue;
            if (j == 4) break;
            sum += j;
        }
        for (int k = 0; k < 2; k++) {
            if (k == 0) continue;
            hits++;
        }
        if (i >= 5) break;
    }
    printif(i);
    printif(":");
    printif(sum);
    printif(":");
    printif(hits);
    printif("\\n");
    return 0;
}
"""
        result = self.build_and_run("s2_nested", source)
        self.assertEqual((result.returncode, result.stdout), (0, b"5:15:3\n"))

    def test_s2_ir_has_for_labels_and_compound_binary_op(self) -> None:
        ir = xcc0.compile_to_ir("""#x headed
int main() {
    int sum = 0;
    for (int i = 0; i < 3; i++) {
        if (i == 1) continue;
        sum %= 3;
    }
    return sum;
}
""")
        labels = [ins.args[0] for ins in ir.instructions if ins.op == "label"]
        self.assertEqual(sum(name.startswith("for_start_") for name in labels), 1)
        self.assertEqual(sum(name.startswith("for_step_") for name in labels), 1)
        self.assertEqual(sum(name.startswith("for_end_") for name in labels), 1)
        self.assertTrue(any(ins.op == "jump_if_zero" for ins in ir.instructions))
        self.assertTrue(any(ins.op == "binary" and ins.args[1] == "%" for ins in ir.instructions))

    def test_s2_frontend_diagnostics(self) -> None:
        cases = [
            ("XCC3012", "break outside loop", "#x headed\nint main() { break; return 0; }\n"),
            ("XCC3013", "continue outside loop", "#x headed\nint main() { continue; return 0; }\n"),
            ("XCC3001", "unknown compound target", "#x headed\nint main() { total += 1; return 0; }\n"),
            ("XCC3001", "increment unknown", "#x headed\nint main() { total++; return 0; }\n"),
            ("XCC3003", "non-int compound value", '#x headed\nint main() { int x = 1; x %= "z"; return x; }\n'),
            ("XCC2011", "non-clause in for init", "#x headed\nint main() { for (break; ; ) { } return 0; }\n"),
        ]
        for code, label, source in cases:
            with self.subTest(label=label):
                with self.assertRaises(xcc0.XccError) as cm:
                    xcc0.compile_to_ir(source)
                self.assertEqual(cm.exception.code, code)

    def test_division_fatal_checks_return_255(self) -> None:
        cases = {
            "s2_divzero": """#x headed
int main() {
    int zero = 0;
    return 10 / zero;
}
""",
            "s2_divoverflow": """#x headed
int main() {
    int low = -2147483647 - 1;
    int minus_one = -1;
    return low % minus_one;
}
""",
        }
        for stem, source in cases.items():
            with self.subTest(stem=stem):
                result = self.build_and_run(stem, source)
                self.assertEqual((result.returncode, result.stdout), (255, b""))

    def test_checked_in_s2_example_runs_as_documented(self) -> None:
        src = ROOT / "examples" / "xcc0_s2_frontend.x"
        exe = self.tmp / "s2_example.exe"
        xcc0.build_file(src, exe)
        ran = subprocess.run([str(exe)], capture_output=True, timeout=10)
        self.assertEqual(ran.returncode, 0)
        self.assertEqual(ran.stdout, b"even_sum=20\nmix=1\ndivmod=-3,-1\ndigits=5\n")


if __name__ == "__main__":
    unittest.main()
