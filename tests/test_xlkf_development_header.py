"""xlkf.xh is a real development-header umbrella over xdif.xh and xalg.xh."""
from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest
import uuid
from unittest import mock

from xcf.diagnostics import DiagnosticError
from xlang import basiclib as bl
from xlang.backends.native import NativeBackend
from xlang.driver import Compiler
from xlang.modes import header_spans
from xlang.parser import Parser


ROOT = Path(__file__).resolve().parents[1]
XDIF_FUNCTIONS = ["x_abs", "x_gcd", "x_repeat", "x_clamp"]
XALG_FUNCTIONS = [
    "x_min", "x_max", "x_lcm", "x_power", "x_factorial", "x_fibonacci",
    "x_is_prime", "x_digit_sum", "x_sign", "x_is_even", "x_digit_count",
    "x_isqrt", "x_is_perfect_square",
]


class XlkfDevelopmentHeaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.tmp = ROOT / ".testtmp" / ("xlkf-dev-header-" + uuid.uuid4().hex[:8])
        cls.tmp.mkdir(parents=True, exist_ok=False)
        cls.compiler = Compiler(NativeBackend())

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def frontend(self, text: str):
        return self.compiler.frontend(text, str(self.tmp / "xlkf-use.x"))

    def test_manifest_is_comments_and_one_x_header_declaring_allowlisted_children(self) -> None:
        self.assertEqual(
            set(bl.SOURCE_LIBRARY_NAMES),
            {"xdif.xh", "xalg.xh", "xlkf.xh"},
        )
        path, text = bl.read_source_library("xlkf.xh")
        self.assertEqual(path, ROOT / "lib" / "xlkf.xh")
        headers = header_spans(text)
        self.assertEqual([(h.kind, h.line) for h in headers], [("xiflook", 7)])
        header = text[headers[0].start:headers[0].end]
        inner = header[header.index("<") + 1:header.rindex(">")]
        declared = tuple(part.strip() for part in inner.split(","))
        self.assertEqual(declared, bl.SOURCE_LIBRARY_UMBRELLAS["xlkf.xh"])
        self.assertTrue(all(name in bl.SOURCE_LIBRARY_NAMES for name in declared))
        # xlkf is an umbrella, not a second copy of either library's source.
        code_lines = [
            line.strip() for line in text.splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        self.assertEqual(code_lines, [])
        with self.assertRaises(ValueError):
            bl.load_library("xlkf.xh")

    def test_umbrella_expands_children_in_dependency_order_and_deduplicates(self) -> None:
        self.assertEqual(bl.resolve_libraries("#xiflook<xlkf.xh>\nprintif(1)\n"),
                         ("astdio.xh", "xlkf.xh"))
        self.assertEqual(bl.ordered_source_libraries(("astdio.xh", "xlkf.xh")),
                         ("xdif.xh", "xalg.xh"))
        self.assertEqual(bl.ordered_source_libraries(("astdio.xh", "xalg.xh", "xlkf.xh")),
                         ("xdif.xh", "xalg.xh"))
        self.assertEqual(bl.ordered_source_libraries(("astdio.xh", "xlkf.xh", "xdif.xh")),
                         ("xdif.xh", "xalg.xh"))
        # The plain child still follows the historical explicit-dependency rule.
        self.assertEqual(bl.ordered_source_libraries(("astdio.xh", "xalg.xh")),
                         ("xalg.xh",))

    def test_one_umbrella_header_exposes_all_xdif_and_xalg_functions(self) -> None:
        source = "#xiflook<xlkf.xh>\nprintif(x_min(-7, 3))\n"
        module = self.frontend(source)
        self.assertEqual([fn.name for fn in module.functions], XDIF_FUNCTIONS + XALG_FUNCTIONS)
        self.assertEqual(len(module.functions), 17)
        # The umbrella itself is a manifest, never a runtime or astdio export.
        program = Parser(source, str(self.tmp / "xlkf-use.x")).parse()
        self.assertTrue(all(fn.span.source == str(ROOT / "lib" / "xdif.xh") for fn in program.functions[:4]))
        self.assertTrue(all(fn.span.source == str(ROOT / "lib" / "xalg.xh") for fn in program.functions[4:]))

    def test_umbrella_plus_old_child_headers_is_still_accepted(self) -> None:
        for header in ("#xiflook<xlkf.xh, xalg.xh, xdif.xh>",
                       "#xiflook<xalg.xh, xlkf.xh, xdif.xh>"):
            with self.subTest(header=header):
                module = self.frontend(header + "\nprintif(x_gcd(84, 30))\n")
                names = [fn.name for fn in module.functions]
                self.assertEqual(names, XDIF_FUNCTIONS + XALG_FUNCTIONS)
                self.assertEqual(len(names), len(set(names)))

    def test_native_umbrella_example_runs_without_host_compiler_or_python(self) -> None:
        source = (ROOT / "examples" / "xlkf_development_header.x").read_text(encoding="utf-8")
        exe = self.tmp / "xlkf-native.exe"
        with mock.patch("subprocess.Popen", side_effect=AssertionError("host tool invoked")):
            module = self.compiler.frontend(source, str(ROOT / "examples" / "xlkf_development_header.x"))
            self.assertEqual(len(module.functions), 17)
            built = self.compiler.backend.build(module, exe)
        self.assertTrue(built.exists())
        result = subprocess.run([str(exe)], capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8"),
                         "9\n6\nababab\n100\n-7\n1024\n120\n9\n")

    def test_plain_xalg_still_requires_its_dependency_and_umbrella_is_not_a_callable(self) -> None:
        with self.assertRaises(DiagnosticError) as caught:
            self.frontend("#xiflook<xalg.xh>\nprintif(x_min(-7, 3))\n")
        self.assertEqual(caught.exception.code, "XV3213")
        with self.assertRaises(DiagnosticError) as caught:
            self.frontend("#xiflook<xlkf.xh>\nprintif(xlkf.xh)\n")
        self.assertEqual(caught.exception.code, "XV3201")


if __name__ == "__main__":
    unittest.main()
