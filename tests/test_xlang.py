"""X v0.1.1 compiler tests: front end, typed IR, injection, native artifacts."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from xcf.diagnostics import BackendError, DiagnosticError
from xlang import (M_COMPATIBILITY_GENERATION, RELEASE_CHANNEL,
                   X_GRAMMAR_GENERATION, __version__)
from xlang.backends.base import BackendInfo, EmitOnlyBackend
from xlang.backends.cpp import CppBackend
from xlang.driver import Compiler
from xlang.modes import (
    HEADED,
    HEADLESS,
    detect_mode,
    header_spans,
    inspect_source,
)

SUM = "dif sum（int/int……）：\n    sum=a+b+……\n"


class FrontendTests(unittest.TestCase):
    def setUp(self) -> None:
        self.compiler = Compiler()

    def ir(self, text: str):
        return self.compiler.frontend(text, "unit.x")

    def failure(self, text: str):
        with self.assertRaises(DiagnosticError) as caught:
            self.ir(text)
        return caught.exception

    def test_version_and_ir_format(self) -> None:
        self.assertEqual(__version__, "0.1.1-beta")
        self.assertEqual(RELEASE_CHANNEL, "beta")
        self.assertEqual(self.ir("printif(1)\n").format, "xcf-ir/0.2")

    def test_x_headers_and_headless_share_emitted_cpp_c_header_is_rejected(self) -> None:
        body = 'printif("X:"+str(sum(1,2)))\n' + SUM
        expected = self.compiler.emit(self.ir(body))
        variants = [
            "#xiflook<>\n" + body,
            "#xiflook<  >\n" + body,
            "#xiflook<astdio.xh>\n" + body,
            "## comment\r\n" + body.replace("\n", "\r\n"),
        ]
        for index, text in enumerate(variants):
            with self.subTest(variant=index):
                self.assertEqual(self.compiler.emit(self.ir(text)), expected)
        for header in ("#include<>\n", "#include <stdio.h>\n"):
            self.assertEqual(self.failure(header + body).code, "XV1010")

    def test_currently_implemented_general_surface_is_mode_neutral(self) -> None:
        # Aster's default-general rule (2026-12-20): these implemented
        # functions are not declared headed-only, so both modes may call them.
        cases = {
            "printif + str": 'printif("value=" + str(1 + 2))\n',
            "dif": SUM + "printif(sum(1, 2, 3))\n",
            "uibox": 'uibox("标题", "正文")\n',
        }
        for name, body in cases.items():
            with self.subTest(surface=name):
                plain = self.ir(body)
                self.assertEqual(plain.mode, HEADLESS)
                baseline = self.compiler.emit(plain)
                for header in ("#xiflook<>", "#xiflook<  >"):
                    headed = self.ir(header + "\n" + body)
                    self.assertEqual(headed.mode, HEADED)
                    self.assertEqual(self.compiler.emit(headed), baseline)
                self.assertEqual(self.failure("#include<>\n" + body).code, "XV1010")

    def test_program_not_empty_and_lexical_diagnostics(self) -> None:
        for text, code in [
            ("## comment\n\n", "XV2002"),
            ("#xiflook<>\n## just a comment\n", "XV2002"),
            ('printif("a\n', "XV1002"),
            ('printif(\t1)\n', "XV1003"),
            ('printif("""unterminated)\n', "XV1002"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.failure(text).code, code)

    def test_mode_is_derived_from_x_header_and_c_header_is_diagnosed(self) -> None:
        cases = [
            ("printif(1)\n", HEADLESS, (), ()),
            ("## old single-line comment\nprintif(1)\n", HEADLESS, (), ()),
            ("# block comment #\nprintif(1)\n", HEADLESS, (), ()),
            ("#xiflook<>\nprintif(1)\n", HEADED, (), (1,)),
            ("#xiflook<  >\nprintif(1)\n", HEADED, (), (1,)),
            ("#xiflook<astdio.xh>\nprintif(1)\n", HEADED, (), (1,)),
            ("## comment\n\n  #xiflook<>  \nprintif(1)\n", HEADED, (), (3,)),
            ('s="#include<>"\nprintif(s)\n', HEADLESS, (), ()),
            ("\ufeff#xiflook<>\nprintif(1)\n", HEADED, (), (1,)),
            ("#xiflook<>\r\nprintif(1)\r\n", HEADED, (), (1,)),
        ]
        for text, mode, c_lines, x_lines in cases:
            with self.subTest(text=text):
                info = inspect_source(text)
                self.assertEqual(info.name, mode)
                self.assertEqual(info.c_header_lines, c_lines)
                self.assertEqual(info.x_header_lines, x_lines)
                self.assertEqual(detect_mode(text), mode)
                module = self.ir(text)
                self.assertEqual(module.mode, mode)
                obj = json.loads(module.to_json())
                self.assertEqual(obj["mode"], mode)
                self.assertEqual(obj["format"], "xcf-ir/0.2")
        for header, line in [
            ("#include<>\n", 1), ("#include <stdio.h>\n", 1),
            ("## comment\n\n  #include<>  \n", 3),
            ("\ufeff#include<>\n", 1), ("#include<>\r\n", 1),
        ]:
            with self.subTest(c_header=header):
                info = inspect_source(header + "printif(1)\n")
                self.assertEqual(info.c_header_lines, (line,))
                self.assertEqual(info.name, HEADLESS)
                self.assertEqual(self.failure(header + "printif(1)\n").code, "XV1010")

    def test_header_spans_cover_only_valid_mode_header_tokens(self) -> None:
        text = (
            "\ufeff#include<>\r\n"
            "## ordinary\r\n"
            "  #xiflook<raw payload>\r\n"
            "# block comment\r\n"
            "#include<not-a-header>\r\n"
            "# closes here\r\n"
            'printif("#include<>")\r\n'
            "\t# include <x> trailing\r\n"
        )
        normalized = text.replace("\r\n", "\n")
        spans = header_spans(text)
        self.assertEqual(
            [
                (span.kind, span.line, normalized[span.start:span.end])
                for span in spans
            ],
            [
                ("include", 1, "#include<>"),
                ("xiflook", 3, "#xiflook<raw payload>"),
                ("include", 8, "# include <x>"),
            ],
        )
        self.assertEqual(
            [(span.kind, span.line) for span in spans],
            [("include", 1), ("xiflook", 3), ("include", 8)],
        )

    def test_x011_comments_recommended_delimiters_and_strings(self) -> None:
        module = self.ir(
            '## single line\n'
            '# multiline starts here\n'
            '  it spans lines and even "quotes"\n'
            '#\n'
            'message = "## not a comment # nor this"\n'
            'printif(message) ## trailing comment\n'
            "# inline block #\n"
            'printif("visible")\n'
        )
        self.assertEqual(module.mode, HEADLESS)
        self.assertEqual(len(module.statements), 3)
        # String literals survive into the explicit C++ mapping.  Native
        # emit() is machine code, so use the legacy backend for text checks.
        emitted = Compiler(CppBackend()).emit(module)
        self.assertIn("## not a comment # nor this", emitted)
        self.assertIn("visible", emitted)
        self.assertNotIn("unseen", emitted)

    def test_x011_single_hash_is_strict_and_block_comments_do_not_nest(self) -> None:
        for text in [
            "printif(1) # old style comment\n",
            "# never closed\nprintif(1)\n",
            "# outer # inner #\n",
            "# block comment hides next header\n#include<>\n#\nprintif(1)\n",
            "#include\nprintif(1)\n",
            "#includex<>\nprintif(1)\n",
        ]:
            with self.subTest(text=text):
                problem = self.failure(text)
                self.assertEqual(problem.code, "XV1004")
                self.assertIn("未闭合", str(problem))

    def test_headless_first_slice_uses_the_shared_typed_core(self) -> None:
        source = (
            'greeting = "headless"\n'
            "i = 0\n"
            "sum = 0\n"
            "while i < 4:\n"
            "    sum = sum + i\n"
            "    i = i + 1\n"
            'printif(greeting + ":" + str(sum))\n'
        )
        module = self.ir(source)
        self.assertEqual(module.mode, HEADLESS)
        self.assertEqual(module.format, "xcf-ir/0.2")
        obj = json.loads(module.to_json())
        self.assertEqual(obj["mode"], "headless")
        self.assertEqual([s["kind"] for s in obj["statements"]], [
            "ir.assign", "ir.assign", "ir.assign", "ir.while", "ir.print"
        ])
        self.assertEqual(self.compiler.emit(module), self.compiler.emit(self.ir("#xiflook<>\n" + source)))

    def test_precedence_grouping_and_unary_ir(self) -> None:
        module = self.ir("printif(1+2*3-(4-5))\n")
        # Front-end succeeds and lowering preserves a non-trivial expression.
        self.assertEqual(len(module.statements), 1)
        self.assertIn('"op": "*"', module.to_json())
        self.assertIn('"op": "-"', module.to_json())
        bad = self.failure("printif(1+)\n")
        self.assertEqual(bad.code, "XV2013")

    def test_assignment_and_function_scope(self) -> None:
        module = self.ir("x=1\nifs x==1:\n    x=x+1\nprintif(x)\n")
        self.assertEqual([(n, t.value) for n, t in module.symbols], [("x", "int")])
        # Aster's first-hand definition (§36) gives ordinary locals one
        # function/program scope; a control block does not leak-hide them.
        visible = self.ir("ifs 1==1:\n    inside=1\nprintif(inside)\n")
        self.assertEqual([(n, t.value) for n, t in visible.symbols], [("inside", "int")])
        # The single scope also catches conflicting types across siblings.
        self.assertEqual(
            self.failure('ifs 1==1:\n    branch=1\nelse:\n    branch="s"\n').code,
            "XV3302",
        )

    def test_type_rules_for_int_str_and_mixed_operators(self) -> None:
        for text, code in [
            ('printif("a"+1)\n', "XV3203"),
            ('printif(1+"a")\n', "XV3203"),
            ('printif(-"a")\n', "XV3202"),
            ('printif("a"-"b")\n', "XV3204"),
            ('printif(str())\n', "XV3210"),
            ('printif(str(1,2))\n', "XV3210"),
            ('x=1\nx="a"\n', "XV3302"),
            ('ifs "a"<"b":\n    printif(1)\n', "XV3222"),
        ]:
            with self.subTest(text=text.strip()):
                self.assertEqual(self.failure(text).code, code)

    def test_reserved_duplicate_and_forward_function_rules(self) -> None:
        self.assertEqual(
            self.failure("dif str（int/int……）：\n    str=a+b+……\n").code, "XV3102"
        )
        self.assertEqual(
            self.failure(SUM + SUM).code, "XV3103"
        )
        self.assertEqual(
            self.failure("printif(str)\n").code,
            "XV3201",
        )
        bad_shape = self.failure("dif f（int/int……）：\n    f=a*b+……\n")
        self.assertIn(bad_shape.code, {"XV2001", "XV3113"})
        missing_tail = self.failure("dif f（int/int……）：\n    f=a+b\n")
        self.assertEqual(missing_tail.code, "XV3116")
        wrong_head = self.failure("dif f（int……）：\n    f=a+……\n")
        self.assertEqual(wrong_head.code, "XV3104")

    def test_sum_call_requires_at_least_two_but_has_no_sixteen_cap(self) -> None:
        self.assertEqual(self.failure(SUM + "printif(sum(1))\n").code, "XV3214")
        self.assertEqual(self.failure(SUM + 'printif(sum(1,"a"))\n').code, "XV3215")
        # Definition §72: at least two actual int arguments, no artificial cap.
        for count in (16, 17, 64):
            with self.subTest(count=count):
                module = self.ir(SUM + f"printif(sum({','.join(['1']*count)}))\n")
                self.assertEqual(len(module.functions), 1)

    def test_int_literal_range_is_checked_with_helpful_loint_hint(self) -> None:
        for text in ["x=4294967297\n", "x=-4294967297\n"]:
            try:
                self.ir(text)
            except DiagnosticError as exc:
                self.assertEqual(exc.code, "XV3101")
                self.assertIn("loint", exc.render())
            else:
                self.fail(text)
        self.ir("printif(-4294967296+1)\n")
        self.ir("printif(4294967296-1)\n")

    def test_dif_forms_aliases_and_multiline_body_limit(self) -> None:
        module = self.ir(SUM)
        self.assertEqual(len(module.functions), 1)
        self.assertTrue(module.functions[0].variadic)
        self.assertEqual(module.functions[0].target, "sum")
        err = self.failure("dif add（int/int……）：\n    add=a+b+……\n    add=add\n")
        self.assertEqual(err.code, "XV2023")
        inside = self.failure("ifs 1==1:\n    dif f（int/int……）：\n        f=a+b+……\n")
        self.assertIn(inside.code, {"XV2001", "XV2022"})

    def test_if_elif_else_while_ast_lowers(self) -> None:
        module = self.ir(
            "i=0\n"
            "while i<3:\n"
            "    if i==0:\n"
            "        printif(\"zero\")\n"
            "    elif i==1:\n"
            "        printif(\"one\")\n"
            "    else:\n"
            "        printif(\"two\")\n"
            "    i=i+1\n"
        )
        json_obj = json.loads(module.to_json())
        kinds = [s["kind"] for s in json_obj["statements"]]
        self.assertEqual(kinds, ["ir.assign", "ir.while"])
        self.assertEqual(
            [b["condition"]["op"] for b in json_obj["statements"][1]["body"][0]["branches"]],
            ["==", "=="],
        )

    def test_indentation_and_control_statement_diagnostics(self) -> None:
        for text, code in [
            ("while 1:\n    printif(1)\n", "XV2020"),
            ("ifs 1==1:\nprintif(1)\n", "XV2024"),
            ("ifs 1==1:\n    printif(1)\n        printif(2)\n", "XV2005"),
            ("elif 1==1:\n    printif(1)\n", "XV2021"),
            ("else:\n    printif(1)\n", "XV2021"),
            ("for i=0<3:\n    printif(i)\n", "XV2006"),
            ("return 1\n", "XV2001"),
        ]:
            with self.subTest(text=text.splitlines()[0]):
                self.assertEqual(self.failure(text).code, code)

    def test_uibox_type_rules_and_no_console_mixing(self) -> None:
        gui = self.ir('uibox("title", "body" + str(1))\n')
        self.assertTrue(gui.uses_gui)
        # This legacy assertion describes the explicit C++ mapping.  The
        # default Compiler() now selects the native x64 backend.
        cpp = Compiler(CppBackend()).emit(gui)
        self.assertIn("wWinMain", cpp)
        self.assertIn("MessageBoxW", cpp)
        self.assertNotIn("int main()", cpp)
        self.assertEqual(self.failure('uibox("t", 1)\n').code, "XV3311")
        self.assertEqual(
            self.failure('printif("console")\nuibox("t", "b")\n').code, "XV3320"
        )

    def test_checked_arithmetic_is_emitted_and_original_ir_is_serializable(self) -> None:
        # Legacy explicit-C++ expectation: checked xrt helpers are not the
        # now-default native cyclic arithmetic contract.
        cpp = Compiler(CppBackend()).emit(self.ir("x=1\ny=(x+2)*3\nwhile y>2:\n    y=y-1\nprintif(y)\n"))
        for helper in ("xrt_add", "xrt_sub", "xrt_mul", "while (true)"):
            self.assertIn(helper, cpp)
        obj = json.loads(self.ir('s="a"+str(1)\nprintif(s)\n').to_json())
        self.assertTrue(obj["uses_gui"] is False)
        self.assertEqual(obj["symbols"], [{"name": "s", "type": "str"}])

    def test_emit_is_deterministic_and_frontend_independent_of_gxx(self) -> None:
        old = os.environ.get("X_GXX")
        os.environ["X_GXX"] = str(ROOT / ".tmp" / "no-such-gxx.exe")
        try:
            first = Compiler().emit(self.ir(SUM + "printif(sum(1,2))\n"))
            second = Compiler().emit(self.ir(SUM + "printif(sum(1,2))\n"))
        finally:
            if old is None:
                os.environ.pop("X_GXX", None)
            else:
                os.environ["X_GXX"] = old
        self.assertEqual(first, second)

    def test_backend_is_replaceable_without_touching_frontend(self) -> None:
        class CaptureBackend(EmitOnlyBackend):
            info = BackendInfo("capture", "json text", (), ("test",))

            def emit(self, module):
                return module.to_json()

        compiler = Compiler(CaptureBackend())
        module = compiler.frontend("printif(1+2)\n", "inj.x")
        self.assertEqual(compiler.emit(module), module.to_json())


class NativeXTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("xlang-" + uuid.uuid4().hex[:10])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        # Compatibility preservation suite for the pre-native checked backend.
        cls.compiler = Compiler(CppBackend())
        cls.exe = {}

        programs = {
            "core": (
                SUM
                + 'greeting="X v0.1.1"\n'
                "i=0\neven=0\nodd=0\n"
                "while i<6:\n"
                "    ifs i%2==0:\n"
                "        even=even+i\n"
                "    ifs i==5:\n"
                "        odd=odd+3\n"
                "    else:\n"
                "        odd=odd+i\n"
                "    i=i+1\n"
                'ifs even==6:\n    printif(greeting+" even="+str(even)+", odd="+str(odd))\nelse:\n    printif("wrong branch")\n'
                'printif("add="+str(sum(even,odd,1)))\n'
                'printif("div="+str(-4294967296/3)+" mod="+str(-4294967296%3))\n'
                'printif("prec="+str(1+2*3-(4-5)))\n'
            ),
            "overflow_step": (
                "x=4294967296\nprintif(x)\nx=x+1\nprintif(x)\n"
            ),
            "overflow_func": "printif(sum(-4294967296,-1))\n" + SUM,
            "divzero": 'printif("before")\nq=1/0\nprintif(q)\n',
            "modzero": 'printif("before")\nx=1%0\nprintif(x)\n',
            "bytes": 's="A\\u4f60\\u0000B\\nC"\nprintif(s)\n',
            "ui": (
                "title=\"X v0.1.1 · 测试原生窗口\"\n"
                "message=\"变量与分支工作正常。\"\n"
                "ifs 3==3:\n"
                '    message=message+"\\n"+"1+2+3="+str(1+2+3)\n'
                "uibox(title, message)\n"
            ),
        }
        for name, text in programs.items():
            cls.exe[name] = cls.compiler.build_text(
                text, f"<test:{name}>", cls.tmp / f"{name}.exe"
            ).output

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def run_exe(self, name: str):
        return subprocess.run(
            [str(self.exe[name])], stdin=subprocess.DEVNULL,
            capture_output=True, timeout=15,
        )

    def test_console_core_branch_loop_string_concat_and_sum(self) -> None:
        result = self.run_exe("core")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(
            result.stdout.decode("utf-8"),
            "X v0.1.1 even=6, odd=7\nadd=14\ndiv=-1431655765 mod=-1\nprec=8\n",
        )

    def test_runtime_overflow_stops_after_flushed_output(self) -> None:
        result = self.run_exe("overflow_step")
        self.assertEqual(result.returncode, 4)
        self.assertEqual(result.stdout, b"4294967296\n")
        self.assertEqual(
            result.stderr,
            b"runtime error XRT01: int overflow in + (4294967296 + 1 = 4294967297); use loint\n",
        )

    def test_overflow_inside_variadic_function(self) -> None:
        result = self.run_exe("overflow_func")
        self.assertEqual(result.returncode, 4)
        self.assertEqual(result.stdout, b"")
        self.assertEqual(
            result.stderr,
            b"runtime error XRT01: int overflow in + (-4294967296 + -1 = -4294967297); use loint\n",
        )

    def test_division_and_modulo_by_zero_are_checked(self) -> None:
        division = self.run_exe("divzero")
        self.assertEqual(division.returncode, 4)
        self.assertEqual(division.stdout, b"before\n")
        self.assertEqual(
            division.stderr, b"runtime error XRT02: int division by zero\n"
        )
        modulo = self.run_exe("modzero")
        self.assertEqual(modulo.returncode, 4)
        self.assertEqual(modulo.stdout, b"before\n")
        self.assertEqual(
            modulo.stderr, b"runtime error XRT02: int modulo by zero\n"
        )

    def test_utf8_nul_and_lf_are_exact_in_native_stdout(self) -> None:
        result = self.run_exe("bytes")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = "A你\x00B\nC".encode("utf-8") + b"\n"
        self.assertEqual(result.stdout, expected)
        self.assertNotIn(b"\r\n", result.stdout)

    def test_generated_exe_is_gui_subsystem_and_ui_native_window_works(self) -> None:
        raw = self.exe["ui"].read_bytes()
        self.assertEqual(raw[:2], b"MZ")
        pe_offset = struct.unpack_from("<I", raw, 0x3C)[0]
        self.assertEqual(raw[pe_offset:pe_offset + 4], b"PE\x00\x00")
        subsystem = struct.unpack_from("<H", raw, pe_offset + 24 + 68)[0]
        self.assertEqual(subsystem, 2)  # IMAGE_SUBSYSTEM_WINDOWS_GUI
        cpp = self.compiler.emit(self.compiler.frontend(self._ui_source(), "ui.x"))
        self.assertIn("MessageBoxW", cpp)
        self.assertIn("wWinMain", cpp)

        proc = subprocess.Popen(
            [str(self.exe["ui"])], stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        user32 = ctypes.windll.user32
        user32.FindWindowW.restype = wt.HWND
        title = "X v0.1.1 · 测试原生窗口"
        hwnd = 0
        try:
            for _ in range(60):
                time.sleep(0.1)
                hwnd = user32.FindWindowW(None, title)
                if hwnd and user32.IsWindowVisible(hwnd):
                    break
            self.assertTrue(hwnd, "原生窗口未出现")
            texts: list[str] = []
            callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

            def collect(child, _lparam):
                buf = ctypes.create_unicode_buffer(2048)
                user32.GetWindowTextW(child, buf, 2048)
                if buf.value:
                    texts.append(buf.value)
                return True

            user32.EnumChildWindows(hwnd, callback_type(collect), 0)
            self.assertIn("确定", texts)
            self.assertIn("变量与分支工作正常。\n1+2+3=6", texts)
            user32.PostMessageW(hwnd, 0x0010, 0, 0)
            self.assertEqual(proc.wait(timeout=10), 0)
        finally:
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)

    @staticmethod
    def _ui_source() -> str:
        return (
            'title="X v0.1.1 · 测试原生窗口"\n'
            "message=\"变量与分支工作正常。\"\n"
            "ifs 3==3:\n"
            '    message=message+"\\n"+"1+2+3="+str(1+2+3)\n'
            "uibox(title, message)\n"
        )

    def test_backend_rejects_output_outside_repo_before_launching(self) -> None:
        with self.assertRaises(BackendError) as caught:
            self.compiler.build_text("printif(1)\n", "<x>", ROOT.parent / "x-outside-test.exe")
        self.assertEqual(caught.exception.code, "XCF9001")
        self.assertFalse((ROOT.parent / "x-outside-test.exe").exists())


class CliTests(unittest.TestCase):
    def run_cli(self, *args: str, env=None):
        return subprocess.run(
            [sys.executable, "-B", "-X", "utf8", "-m", "xlang", *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=30, env=env,
        )

    def test_version_info_check_json_and_error_exit_codes(self) -> None:
        version = self.run_cli("version")
        self.assertEqual(version.returncode, 0)
        self.assertEqual(
            version.stdout,
        "X v0.1.1; compiler 0.1.1-beta; xcf-ir/0.2; grammar X-0.1.3; compat M-0.1.1\n",
        )
        self.assertEqual(X_GRAMMAR_GENERATION, "X-0.1.3")
        self.assertEqual(M_COMPATIBILITY_GENERATION, "M-0.1.1")
        info = self.run_cli("info")
        self.assertEqual(info.returncode, 0)
        self.assertIn("compiler: 0.1.1-beta", info.stdout)
        self.assertIn("grammar-generation: X-0.1.3", info.stdout)
        self.assertIn("compatibility-generation: M-0.1.1", info.stdout)
        self.assertIn("borrowed:", info.stdout)
        self.assertIn("planned exit", info.stdout)
        tmp = ROOT / ".testtmp" / ("xlang-cli-" + uuid.uuid4().hex[:8])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            good = tmp / "good.x"
            good.write_text(SUM + 'printif("ok:"+str(sum(1,2)))\n', encoding="utf-8")
            checked = self.run_cli("check", str(good), "--json")
            self.assertEqual(checked.returncode, 0, checked.stderr)
            obj = json.loads(checked.stdout)
            self.assertEqual(obj["ok"], True)
            self.assertEqual(obj["ir"], "xcf-ir/0.2")
            self.assertEqual(obj["symbols"], [])
            bad = tmp / "bad.x"
            bad.write_text("printif(4294967297)\n", encoding="utf-8")
            err = self.run_cli("check", str(bad))
            self.assertEqual(err.returncode, 1)
            self.assertIn("error XV3101", err.stderr)
            self.assertNotIn("Traceback", err.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_ir_and_emit_cpp_work_without_gxx(self) -> None:
        tmp = ROOT / ".testtmp" / ("xlang-cli-" + uuid.uuid4().hex[:8])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            source = tmp / "p.x"
            source.write_text(SUM + "x=1+2\nprintif(sum(x,2))\n", encoding="utf-8")
            env = os.environ.copy()
            env["X_GXX"] = str(tmp / "missing-gxx.exe")
            ir = self.run_cli("ir", str(source), env=env)
            self.assertEqual(ir.returncode, 0, ir.stderr)
            obj = json.loads(ir.stdout)
            self.assertEqual(obj["format"], "xcf-ir/0.2")
            self.assertEqual(obj["language_version"], "0.1.1")
            cpp = self.run_cli("emit-cpp", str(source), env=env)
            self.assertEqual(cpp.returncode, 0, cpp.stderr)
            self.assertIn("Generated by X v0.1.1", cpp.stdout)
            self.assertIn("xfn_sum", cpp.stdout)
            self.assertIn("xrt_add", cpp.stdout)
            target = tmp / "p.exe"
            # X Studio/CLI now default to the own native backend.  This old
            # diagnostic test explicitly exercises the retained borrowed
            # C++ backend and its missing-g++ failure path.
            failed = self.run_cli("build", str(source), "-o", str(target),
                                  "--backend", "cpp", env=env)
            self.assertEqual(failed.returncode, 2)
            self.assertIn("g++", failed.stderr)
            self.assertFalse(target.exists())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_source_file_utf8_bom_and_invalid_utf8(self) -> None:
        tmp = ROOT / ".testtmp" / ("xlang-cli-" + uuid.uuid4().hex[:8])
        tmp.mkdir(parents=True, exist_ok=False)
        try:
            good = tmp / "bom.x"
            good.write_bytes(b"\xef\xbb\xbf" + 'printif("你好")\n'.encode("utf-8"))
            result = self.run_cli("check", str(good))
            self.assertEqual(result.returncode, 0, result.stderr)
            bad = tmp / "badbytes.x"
            bad.write_bytes(b"printif(1)\n\xff")
            result = self.run_cli("check", str(bad))
            self.assertEqual(result.returncode, 1)
            self.assertIn("XV0002", result.stderr)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
