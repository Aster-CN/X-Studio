"""XCF-0: staged compiler-kernel tests (not a claim of a complete X compiler)."""
from __future__ import annotations

import ctypes
import ctypes.wintypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import unittest
import uuid
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import xcf
from xcf import Compiler, BackendError, DiagnosticError, IRModule
from xcf.ast import (
    CheckedAdd, FunctionDef, IntCall, IntLiteral, NameRef, RestTail, StrConcat,
    StrFromInt, StrLiteral, UiStmt,
)
from xcf.backends.base import BackendInfo, EmitOnlyBackend
from xcf.backends.cpp import CppBackend, generate_cpp
from xcf.driver import BACKEND_FACTORIES, create_backend, load_source
from xcf.ir import IRCall, IRIntToStr, IRPrint, IRShowMessage, IRStrConcat
from xcf.lexer import lex

SUM = "dif sum（int/int……）：\n    sum=a+b+……\n"
CONSOLE = SUM + 'printif（"结果=" + str（sum（1，2，3）））\n'
UI = SUM + 'uibox（"X TITLE", "正文=" + str（sum（-1，2，3）））\n'


def pe_info(raw: bytes) -> tuple[int, int, int]:
    if raw[:2] != b"MZ":
        raise AssertionError("missing MZ")
    pe = int.from_bytes(raw[0x3C:0x40], "little")
    if raw[pe:pe + 4] != b"PE\0\0":
        raise AssertionError("missing PE signature")
    return (
        int.from_bytes(raw[pe + 4:pe + 6], "little"),
        int.from_bytes(raw[pe + 24:pe + 26], "little"),
        int.from_bytes(raw[pe + 24 + 68:pe + 24 + 70], "little"),
    )


class FakeTextBackend(EmitOnlyBackend):
    """A replacement backend proving the driver depends only on the interface."""

    info = BackendInfo("fake-text", "plain inspection text", (), ("xcf front end", "fake backend"))

    def __init__(self) -> None:
        self.prepared: list[str] = []
        self.emitted: list[IRModule] = []

    def prepare(self, module: IRModule) -> None:
        self.prepared.append(module.source_name)

    def emit(self, module: IRModule) -> str:
        self.emitted.append(module)
        return f"FAKE:{len(module.functions)}:{len(module.statements)}:{module.source_name}\n"


class LexerAndSpanTests(unittest.TestCase):
    def test_optional_header_comments_newlines_and_fullwidth_ascii_are_equivalent(self) -> None:
        compiler = Compiler()
        base = CONSOLE
        variants = [
            base,
            "#x headed\n# lead comment\n" + base + "# trailing comment\n\n",
            base.replace("\n", "\r\n"),
            base.replace("\n", "\r"),
            base.replace("（", "(").replace("）", ")").replace("：", ":").replace("，", ","),
        ]
        expected = compiler.emit_text(base, "same.x")
        for index, text in enumerate(variants):
            with self.subTest(index=index):
                self.assertEqual(compiler.emit_text(text, "same.x"), expected)

    def test_tokens_keep_one_based_line_and_column(self) -> None:
        rows = lex('  # note\nprintif（"你好"）\n', "位置.x")
        self.assertEqual(rows[0].indent, 2)
        self.assertEqual([t.kind for t in rows[0].tokens], ["EOF"])
        self.assertEqual(rows[1].number, 2)
        first = rows[1].tokens[0]
        self.assertEqual((first.kind, first.value, first.span.line, first.span.column), ("IDENT", "printif", 2, 1))
        literal = rows[1].tokens[2]
        self.assertEqual((literal.kind, literal.value, literal.span.column), ("STR", "你好", 9))
        with self.assertRaises(DiagnosticError) as ctx:
            Compiler().frontend('printif（"甲" + 乙）\n', "位置.x")
        self.assertEqual((ctx.exception.code, ctx.exception.diagnostic.span.line), ("XCF1001", 1))

    def test_supported_escapes_and_both_quote_kinds(self) -> None:
        program = Compiler().parse('printif("A\\\\B\\n\\r\\t\\u4f60 \\"q\\" \\\'s\\\'")\nprintif(\'单引号\')\n')
        self.assertEqual(program.statements[0].value.value, 'A\\B\n\r\t你 "q" \'s\'')
        self.assertEqual(program.statements[1].value.value, "单引号")

    def test_lexical_failures_have_codes_and_locations(self) -> None:
        cases = {
            '\tprintif("x")\n': "XCF1003",
            'printif("x")\t\n': "XCF1003",
            'printif("unterminated)\n': "XCF1002",
            'printif("bad\\q")\n': "XCF1002",
            'printif("bad\\u12xz")\n': "XCF1002",
            'printif("bad\\ud800")\n': "XCF1002",
            'printif("""triple""")\n': "XCF1002",
            'printif("x") @\n': "XCF1001",
        }
        for text, code in cases.items():
            with self.subTest(text=text.strip()):
                with self.assertRaises(DiagnosticError) as ctx:
                    Compiler().tokens(text, "bad.x")
                self.assertEqual(ctx.exception.code, code)
                self.assertEqual(ctx.exception.diagnostic.span.source, "bad.x")
                self.assertGreaterEqual(ctx.exception.diagnostic.span.line, 1)

    def test_diagnostic_render_is_stable(self) -> None:
        with self.assertRaises(DiagnosticError) as ctx:
            Compiler().frontend('printif("a" + 1)\n', "d.x")
        self.assertEqual((ctx.exception.code, ctx.exception.diagnostic.span.column), ("XCF2026", 15))
        self.assertEqual(
            ctx.exception.render(),
            f"d.x:1:15: error XCF2026: {ctx.exception.diagnostic.message}",
        )


class ParserAndSemanticsTests(unittest.TestCase):
    def error(self, text: str, code: str | None = None) -> DiagnosticError:
        with self.assertRaises(DiagnosticError) as ctx:
            Compiler().frontend(text, "bad.x")
        if code is not None:
            self.assertEqual(ctx.exception.code, code, ctx.exception.render())
        self.assertEqual(ctx.exception.diagnostic.severity, "error")
        return ctx.exception

    def test_parse_only_does_not_resolve_or_range_check(self) -> None:
        program = Compiler().parse("printif(missing(99, 2))\n")
        call = program.statements[0].value
        self.assertIsInstance(call, IntCall)
        self.assertEqual(call.name, "missing")
        self.assertEqual(call.args[0], IntLiteral(99, call.args[0].span))
        self.error("printif(missing(99, 2))\n", "XCF3001")
        self.error("printif(99)\n", "XCF3010")

    def test_ast_shapes_for_sum_string_and_ui(self) -> None:
        compiler = Compiler()
        program = compiler.parse(CONSOLE, "ast.x")
        fn = program.functions[0]
        self.assertIsInstance(fn, FunctionDef)
        self.assertEqual((fn.name, fn.parameter_types, fn.variadic), ("sum", ("int", "int"), True))
        expr = fn.body[0].expression
        self.assertIsInstance(expr, CheckedAdd)
        self.assertIsInstance(expr.right, RestTail)
        self.assertIsInstance(expr.left.left, NameRef)
        self.assertEqual(expr.left.left.name, "a")
        value = program.statements[0].value
        self.assertIsInstance(value, StrConcat)
        self.assertIsInstance(value.parts[0], StrLiteral)
        self.assertIsInstance(value.parts[1], StrFromInt)
        self.assertIsInstance(value.parts[1].value, IntCall)
        model = compiler.check(program)
        self.assertTrue(model.has_print)
        self.assertTrue(model.uses_string)
        self.assertEqual(set(model.functions), {"sum"})
        ui_program = compiler.parse(UI, "ui.x")
        self.assertIsInstance(ui_program.statements[0], UiStmt)
        self.assertIsInstance(ui_program.statements[0].title, StrLiteral)

    def test_parse_level_rejections(self) -> None:
        cases = {
            "": "XCF2002",
            "  \n# only comment\n": "XCF2002",
            "#x headless\nprintif(1)\n": "XCF2003",
            "#x headed\n#x headed\nprintif(1)\n": "XCF2001",
            "  printif(1)\n": "XCF2005",
            "while(1):\n    printif(1)\n": "XCF2001",
            "dif f（int/int……）：\n    f=a+b+……\n    printif(1)\n": "XCF2023",
            "dif f（int/int……）：\nf=a+b+……\n": "XCF2024",
            "dif f（int/int……）：\n": "XCF2024",
            "printif(- -1)\n": "XCF2013",
            'printif("a" + 1)\n': "XCF2026",
            'uibox("t")\n': "XCF2001",
            'printif("x") extra\n': "XCF2001",
        }
        for text, code in cases.items():
            with self.subTest(text=text.strip()):
                self.error(text, code)

    def test_missing_header_or_unknown_calls_rejected(self) -> None:
        self.error('printif("x" + str(missing(1, 2)))\n', "XCF3001")
        self.error('printif("x" + str(nope(1, 2)))\n' + SUM, "XCF3001")
        self.error('printif(f(1, 2))\n', "XCF3001")
        self.error(SUM + 'printif("x" + str(sum(1)))\n', "XCF3002")
        self.error(SUM + 'printif(sum(1))\n', "XCF3002")
        self.error(SUM + "printif(sum())\n", "XCF3002")
        self.assertIsNotNone(Compiler().frontend(SUM + 'printif("x" + str(sum(1, 2, 3)))\n'))
        self.error(SUM + 'printif("x" + str(sum(' + ",".join(["1"] * 17) + ")))\n", "XCF3002")
        self.assertIsNotNone(
            Compiler().frontend(SUM + 'printif("x" + str(sum(' + ",".join(["1"] * 16) + ")))\n")
        )

    def test_bounded_int_literal_edges_everywhere(self) -> None:
        for text in ("printif(16)\n", "printif(-16)\n", 'printif("n=" + str(16))\n', 'uibox("t", "b" + str(-16))\n'):
            with self.subTest(text=text.strip()):
                self.assertIsNotNone(Compiler().frontend(text))
        for text in ("printif(17)\n", "printif(-17)\n", 'printif("n=" + str(17))\n', 'uibox("t", "b" + str(-17))\n'):
            with self.subTest(text=text.strip()):
                err = self.error(text, "XCF3010")
                self.assertIn("loint", err.diagnostic.message)
        self.assertIn("loint", self.error(SUM + 'printif("n=" + str(sum(16, 17)))\n', "XCF3010").diagnostic.message)

    def test_function_shape_reserved_names_and_duplicates(self) -> None:
        self.error("dif f(int):\n    f=a+b+……\n", "XCF3004")
        self.error("dif f(int/int):\n    f=a+b+……\n", "XCF3004")
        self.error("dif f(int/int……):\n    f=a+a+……\n", "XCF3022")
        self.error("dif f(int/int……):\n    g=a+b+……\n", "XCF3022")
        self.error("dif f(int/int……):\n    f=a+b\n", "XCF3022")
        for name in ("printif", "uibox"):
            self.error(f"dif {name}(int/int……):\n    {name}=a+b+……\n", "XCF3003")
        self.error("dif int(int/int……):\n    int=a+b+……\n", "XCF3004")
        self.error("dif twice(int/int……):\n    twice=a+b+……\ndif twice(int/int……):\n    twice=a+b+……\n", "XCF3005")

    def test_console_ui_mix_and_nonexistent_input(self) -> None:
        self.error('printif("a")\nuibox("t", "b")\n', "XCF3008")
        self.error('uibox("t", "b")\nprintif("a")\n', "XCF3008")
        self.error('printif("a" + str(1))\nuibox("t", "b" + str(2))\n', "XCF3008")
        with self.assertRaises(DiagnosticError) as ctx:
            load_source(ROOT / "examples" / f"missing-{uuid.uuid4().hex}.x")
        self.assertEqual(ctx.exception.code, "XCF0000")

    def test_one_structured_error_not_host_exception(self) -> None:
        for text in ('printif("a" + "b" + str(missing(1, 2)))\n', "printif()\n", "dif f(int/int……):\n    f=a+b+……\ndif f(int/int……):\n    f=a+b+……\n"):
            with self.subTest(text=text.splitlines()[0]):
                with self.assertRaises(DiagnosticError) as ctx:
                    Compiler().frontend(text, "diag.x")
                self.assertTrue(ctx.exception.code.startswith("XCF"))
                self.assertIn("diag.x", ctx.exception.render())


class IRAndBackendTests(unittest.TestCase):
    def test_ir_is_typed_normalized_and_declares_its_feature_scope(self) -> None:
        compiler = Compiler()
        module = compiler.frontend(CONSOLE, "ir.x")
        self.assertEqual(len(module.functions), 1)
        fn = module.functions[0]
        self.assertEqual(([p.name for p in fn.fixed_params], [p.type.name for p in fn.fixed_params]), (["a", "b"], ["int", "int"]))
        self.assertEqual((fn.rest_param.name, fn.result_type.name), ("……", "int"))
        self.assertEqual((fn.body.fixed_operands, fn.body.variadic_tail, fn.body.int_type.int_min, fn.body.int_type.int_max), (("a", "b"), "……", -16, 16))
        self.assertFalse(module.needs_native_gui)
        self.assertIsInstance(module.statements[0], IRPrint)
        self.assertIsInstance(module.statements[0].value, IRStrConcat)
        self.assertIsInstance(module.statements[0].value.parts[1], IRIntToStr)
        self.assertIsInstance(module.statements[0].value.parts[1].value, IRCall)
        obj = module.to_obj()
        self.assertEqual(obj["format"], "xcf-ir/0.1")
        self.assertEqual((obj["functions"][0]["name"], obj["functions"][0]["rest_param"]), ("sum", "int"))
        self.assertEqual(obj["functions"][0]["body"], {"op": "checked_add_fold", "operands": ["a", "b"], "tail": "……", "int_domain": [-16, 16]})
        serialized = json.dumps(obj, ensure_ascii=False)
        for foreign in ("g++", "Windows.h", "MessageBoxW", "std::string"):
            self.assertNotIn(foreign, serialized)
        self.assertIn("xcf.semantics.bounded_int", module.features)
        self.assertIn("xcf.semantics.str", module.features)
        self.assertIn("xcf.builtin.printif", module.features)
        self.assertNotIn("xcf.prototype.uibox", module.features)

    def test_ir_ui_marks_prototype_feature_and_native_gui(self) -> None:
        module = Compiler().frontend(UI, "ui-ir.x")
        self.assertTrue(module.needs_native_gui)
        self.assertEqual(len(module.statements), 1)
        self.assertIsInstance(module.statements[0], IRShowMessage)
        self.assertIn("xcf.prototype.uibox", module.features)
        self.assertNotIn("xcf.builtin.printif", module.features)
        self.assertEqual(module.to_obj()["statements"][0]["op"], "uibox")

    def test_cpp_emitter_boundary_text_and_determinism(self) -> None:
        module = Compiler().frontend(CONSOLE, "emit.x")
        backend = CppBackend()
        self.assertEqual(backend.info.name, "cpp")
        self.assertTrue(any("planned exit" in x for x in backend.info.borrowed))
        self.assertTrue(any("front-end" in x for x in backend.info.owned))
        cpp = backend.emit(module)
        self.assertEqual(cpp, backend.emit(module))
        self.assertIn("Generated by XCF-0", cpp)
        self.assertIn("int main()", cpp)
        self.assertNotIn("MessageBoxW", cpp)
        self.assertNotIn("windows.h", cpp)
        self.assertIn("xcf_printif_int", cpp)
        self.assertIn("xcf_add", cpp)
        self.assertIn("XBRT01", cpp.split("int main()", 1)[0])
        self.assertEqual({k: v.__name__ for k, v in BACKEND_FACTORIES.items()}, {"cpp": "CppBackend"})
        with self.assertRaises(DiagnosticError) as ctx:
            create_backend("does-not-exist")
        self.assertEqual(ctx.exception.code, "XCF0100")

    def test_gui_emitter_uses_borrowed_win32_boundary_only_in_gui_mode(self) -> None:
        cpp = Compiler().emit_text(UI, "ui-gen.x")
        for needle in ("#define WIN32_LEAN_AND_MEAN", "#define NOMINMAX", "MessageBoxW", "wWinMain", "MultiByteToWideChar", "xcf_show_message"):
            self.assertIn(needle, cpp)
        self.assertNotIn("std::cout", cpp)
        self.assertNotIn("int main()", cpp)
        self.assertIn("return 1;", cpp)

    def test_string_emitter_escapes_host_injection_and_preserves_embedded_nul(self) -> None:
        source = 'printif("quote=\\" slash=\\\\ nul=\\u0000 end")\n'
        cpp = Compiler().emit_text(source, "esc.x")
        self.assertIn('\\"', cpp)  # escaped quote in the emitted C++ string literal
        self.assertIn("\\000", cpp)
        self.assertIn("sizeof(", cpp)
        self.assertIsInstance(generate_cpp(Compiler().frontend(source, "esc.x")), str)

    def test_driver_can_replace_backend_without_importing_or_spawning_gxx(self) -> None:
        fake = FakeTextBackend()
        temp = ROOT / ".testtmp" / f"xcf-fake-{uuid.uuid4().hex[:8]}"
        temp.mkdir(parents=True, exist_ok=False)
        try:
            with mock.patch.dict(os.environ, {"X_GXX": str(ROOT / "no-such-gxx.exe")}):
                result = Compiler(fake).build_text(CONSOLE, temp / "artifact.txt", "inject.x")
            self.assertEqual(result.backend, "fake-text")
            self.assertEqual(result.module.source_name, "inject.x")
            self.assertEqual(fake.prepared, ["inject.x"])
            self.assertEqual(len(fake.emitted), 1)
            self.assertEqual((temp / "artifact.txt").read_text(encoding="utf-8"), "FAKE:1:1:inject.x\n")
            self.assertFalse((temp / "artifact.exe").exists())
        finally:
            self.assertTrue(temp.resolve().is_relative_to((ROOT / ".testtmp").resolve()))
            shutil.rmtree(temp)

    def test_output_must_stay_under_x_workspace_before_toolchain_runs(self) -> None:
        module = Compiler().frontend(CONSOLE, "guard.x")
        outside = ROOT.parent / f"xcf-never-{uuid.uuid4().hex}.exe"
        with mock.patch.dict(os.environ, {"X_GXX": str(ROOT / "no-such-gxx.exe")}):
            with self.assertRaises(BackendError) as ctx:
                CppBackend().build(module, outside)
        self.assertEqual(ctx.exception.code, "XCF9001")
        self.assertIn("输出必须留在", ctx.exception.render())
        self.assertFalse(outside.exists())
        with mock.patch.dict(os.environ, {"X_GXX": str(ROOT / "no-such-gxx.exe")}):
            with self.assertRaises(BackendError) as ctx2:
                CppBackend().build(module, ROOT / ".tmp" / f"xcf-no-gxx-{uuid.uuid4().hex[:8]}.exe")
        self.assertIn("找不到 C++ 宿主后端", ctx2.exception.render())
        self.assertEqual(ctx2.exception.code, "XCF9001")

    def test_frontend_emit_and_ir_json_work_without_working_host_compiler(self) -> None:
        with mock.patch.dict(os.environ, {"X_GXX": str(ROOT / "no-such-gxx.exe")}):
            compiler = Compiler()
            self.assertIn("xcf_printif", compiler.emit_text(CONSOLE, "emit.x"))
            module = compiler.frontend(UI, "ir.x")
            self.assertEqual(Compiler().emit(module).count("xcf_show_message("), 2)  # definition + call
        self.assertIsNotNone(json.dumps(module.to_obj(), ensure_ascii=False))

    def test_backend_error_is_separate_from_source_diagnostic(self) -> None:
        backend_error = BackendError("toolchain unavailable", code="XCF9123")
        self.assertEqual(backend_error.render(), "backend error XCF9123: toolchain unavailable")
        with self.assertRaises(DiagnosticError) as ctx:
            Compiler().frontend('printif("bad)\n', "err.x")
        self.assertNotIn("backend error", ctx.exception.render())
        self.assertIn("error XCF1002", ctx.exception.render())


class CLITests(unittest.TestCase):
    def run_cli(self, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-m", "xcf", *args], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8", timeout=30,
            env=(None if env is None else env),
        )

    def test_check_ir_and_emit_cpp_commands(self) -> None:
        check = self.run_cli("check", str(ROOT / "examples" / "xb3_console_str.x"))
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertEqual(check.stderr, "")
        self.assertIn("CHECK OK", check.stdout)
        self.assertIn("functions=1 statements=1", check.stdout)
        self.assertIn("xcf.builtin.printif", check.stdout)
        ui_check = self.run_cli("check", str(ROOT / "examples" / "xb3_ui_hello.x"))
        self.assertEqual(ui_check.returncode, 0, ui_check.stderr)
        self.assertIn("xcf.prototype.uibox", ui_check.stdout)
        self.assertNotIn("xcf.builtin.printif", ui_check.stdout)
        ir = self.run_cli("ir", str(ROOT / "examples" / "xb3_ui_hello.x"))
        self.assertEqual(ir.returncode, 0, ir.stderr)
        obj = json.loads(ir.stdout)
        self.assertEqual(obj["format"], "xcf-ir/0.1")
        self.assertEqual(obj["statements"][0]["op"], "uibox")
        emit = self.run_cli("emit-cpp", str(ROOT / "examples" / "xb3_console_str.x"))
        self.assertEqual(emit.returncode, 0, emit.stderr)
        self.assertIn("Generated by XCF-0", emit.stdout)
        self.assertIn("std::string", emit.stdout)
        self.assertNotIn("MessageBoxW", emit.stdout)

    def test_frontend_commands_do_not_need_gxx(self) -> None:
        env = os.environ.copy()
        env["X_GXX"] = str(ROOT / "definitely-missing-gxx.exe")
        for args in (("check", str(ROOT / "examples" / "xb3_console_str.x")), ("emit-cpp", str(ROOT / "examples" / "xb3_ui_hello.x")), ("ir", str(ROOT / "examples" / "xb3_console_str.x"))):
            with self.subTest(args=args[0]):
                result = self.run_cli(*args, env=env)
                self.assertEqual(result.returncode, 0, result.stderr)
                if args[0] == "check":
                    self.assertIn("CHECK OK", result.stdout)
                elif args[0] == "ir":
                    self.assertIn('"format": "xcf-ir/0.1"', result.stdout)
                else:
                    self.assertIn("Generated by XCF-0", result.stdout)

    def test_diagnostic_exit_2_and_no_artifact_on_frontend_failure(self) -> None:
        temp = ROOT / ".testtmp" / f"xcf-bad-{uuid.uuid4().hex[:8]}.x"
        out = ROOT / ".testtmp" / f"xcf-never-{uuid.uuid4().hex[:8]}.exe"
        temp.write_text('printif("unterminated)\n', encoding="utf-8")
        try:
            result = self.run_cli("build", str(temp), "-o", str(out))
        finally:
            temp.unlink(missing_ok=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("error XCF1002", result.stderr)
        self.assertIn(":1:", result.stderr)
        self.assertFalse(out.exists())

    def test_cli_backend_exit_3_for_bad_toolchain_and_outside_output(self) -> None:
        env = os.environ.copy()
        env["X_GXX"] = str(ROOT / "definitely-missing-gxx.exe")
        out = ROOT / ".tmp" / f"xcf-cli-missing-{uuid.uuid4().hex[:8]}.exe"
        result = self.run_cli("build", str(ROOT / "examples" / "xb3_console_str.x"), "-o", str(out), env=env)
        self.assertEqual(result.returncode, 3)
        self.assertIn("backend error XCF9001", result.stderr)
        self.assertFalse(out.exists())
        outside = ROOT.parent / f"xcf-cli-outside-{uuid.uuid4().hex[:8]}.exe"
        result2 = self.run_cli("build", str(ROOT / "examples" / "xb3_console_str.x"), "-o", str(outside), env=env)
        self.assertEqual(result2.returncode, 3)
        self.assertIn("backend error XCF9001", result2.stderr)
        self.assertFalse(outside.exists())

    def test_cli_unknown_backend_is_frontend_configuration_error(self) -> None:
        result = self.run_cli("build", str(ROOT / "examples" / "xb3_console_str.x"), "-o", str(ROOT / ".tmp" / "never-unknown-backend.exe"), "--backend", "rust")
        self.assertEqual(result.returncode, 2)
        self.assertIn("error XCF0100", result.stderr)


class NativeIntegrationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = ROOT / ".testtmp" / f"xcf-{uuid.uuid4().hex[:10]}"
        self.tmp.mkdir(parents=True, exist_ok=False)

    def tearDown(self) -> None:
        target = self.tmp.resolve()
        allowed = (ROOT / ".testtmp").resolve()
        if not target.is_relative_to(allowed) or target == allowed:
            raise AssertionError(f"拒绝清理不在 .testtmp 下的路径：{target}")
        shutil.rmtree(target, ignore_errors=True)

    def test_console_example_builds_as_native_pe_and_prints_exact_utf8_lf(self) -> None:
        result = xcf.build_file(ROOT / "examples" / "xb3_console_str.x", self.tmp / "console.exe")
        self.assertEqual(result.backend, "cpp")
        raw = result.output.read_bytes()
        self.assertEqual(pe_info(raw), (0x8664, 0x20B, 3))
        for borrowed_dll in (b"libstdc++", b"libgcc_s", b"libwinpthread"):
            self.assertNotIn(borrowed_dll, raw)
        run = subprocess.run([str(result.output)], capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, b"")
        self.assertEqual(run.stdout, "X 的字符串已经能进入程序：3\n".encode("utf-8"))

    def test_native_console_string_injection_nul_and_call_order(self) -> None:
        source = self.tmp / "strings.x"
        exe = self.tmp / "strings.exe"
        source.write_text(
            CONSOLE
            + 'printif("quote=\\" slash=\\\\ nul=" + "\\u0000" + " end")\n'
            + 'printif("host-edge=\\"); return 99; //")\n'
            + 'printif("tail")\n', encoding="utf-8",
        )
        xcf.build_file(source, exe)
        run = subprocess.run([str(exe)], capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stderr, b"")
        self.assertEqual(
            run.stdout,
            '结果=6\nquote=" slash=\\ nul=\0 end\nhost-edge="); return 99; //\ntail\n'.encode("utf-8"),
        )

    def test_native_bounded_sum_overflow_diagnostic_stops_at_exit_4(self) -> None:
        source = self.tmp / "overflow.x"
        exe = self.tmp / "overflow.exe"
        source.write_text(
            SUM + 'printif("before")\nprintif(sum(16, 1))\nprintif("after")\n', encoding="utf-8"
        )
        xcf.build_file(source, exe)
        run = subprocess.run([str(exe)], capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 4)
        self.assertEqual(run.stdout, b"before\n")
        self.assertEqual(run.stderr, b"runtime error XBRT01: int overflow in + (16 + 1 = 17); use loint\n")

    def test_native_ui_window_exists_has_expected_title_body_and_closes(self) -> None:
        if os.name != "nt":
            self.skipTest("Windows MessageBoxW 实跑仅适用于 Windows")
        nonce = uuid.uuid4().hex[:10]
        title = f"XCF 验收 {nonce}"
        body_prefix = f"原生窗口；求和={nonce}。\n1+2+3="
        source_text = SUM + f'uibox（"{title}", "{body_prefix.replace(chr(10), chr(92) + "n")}" + str（sum（1，2，3）））\n'
        source = self.tmp / "real_window.x"
        exe = self.tmp / "real_window.exe"
        source.write_text(source_text, encoding="utf-8")
        result = xcf.build_file(source, exe)
        self.assertEqual(pe_info(result.output.read_bytes()), (0x8664, 0x20B, 2))
        proc = subprocess.Popen([str(exe)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        hwnd = 0
        try:
            user32 = ctypes.windll.user32
            for _ in range(200):
                time.sleep(0.1)
                hwnd = int(user32.FindWindowW(None, title) or 0)
                if hwnd and user32.IsWindowVisible(hwnd):
                    break
                if proc.poll() is not None:
                    break
            self.assertTrue(hwnd, f"未找到可见原生窗口，进程退出码={proc.poll()}")
            actual_pid = ctypes.wintypes.DWORD()
            user32.GetWindowThreadProcessId(ctypes.wintypes.HWND(hwnd), ctypes.byref(actual_pid))
            self.assertEqual(actual_pid.value, proc.pid)
            texts: list[tuple[str, str]] = []
            callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

            @callback_type
            def collect(child, lparam):
                del lparam
                buf = ctypes.create_unicode_buffer(4096)
                user32.GetWindowTextW(child, buf, len(buf))
                cls = ctypes.create_unicode_buffer(128)
                user32.GetClassNameW(child, cls, len(cls))
                texts.append((cls.value, buf.value))
                return True

            user32.EnumChildWindows(hwnd, collect, 0)
            self.assertIn(("Static", body_prefix + "6"), texts)
            self.assertTrue(any(cls == "Button" for cls, _ in texts), texts)
        finally:
            if hwnd:
                ctypes.windll.user32.PostMessageW(hwnd, 0x0010, 0, 0)
            try:
                out, err = proc.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                proc.terminate()
                out, err = proc.communicate(timeout=10)
        self.assertEqual((proc.returncode, out, err), (0, b"", b""))


if __name__ == "__main__":
    unittest.main()
