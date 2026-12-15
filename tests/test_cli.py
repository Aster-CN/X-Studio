"""x.py 命令行黑盒测试：退出码、输出与“无头/有头”两条真实路径。"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import unittest
import uuid
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, "-X", "utf8", str(ROOT / "x.py")]
sys.path.insert(0, str(ROOT / "tools"))

import xcore  # noqa: E402

GXX = xcore.find_gxx()


def load_cli_module():
    spec = importlib.util.spec_from_file_location("x_cli_for_tests", ROOT / "x.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CliCase(unittest.TestCase):
    def setUp(self) -> None:
        base = ROOT / ".testtmp"
        base.mkdir(parents=True, exist_ok=True)
        self.tmp = base / f"cli-{uuid.uuid4().hex}"
        self.tmp.mkdir(parents=True, exist_ok=False)
        self.env = os.environ.copy()
        self.env["PYTHONDONTWRITEBYTECODE"] = "1"

    def tearDown(self) -> None:
        target = self.tmp.resolve()
        allowed = (ROOT / ".testtmp").resolve()
        if not target.is_relative_to(allowed) or target == allowed:
            raise AssertionError(f"拒绝清理不在 .testtmp 下的路径：{target}")
        shutil.rmtree(target, ignore_errors=True)

    def write(self, name: str, text: str) -> Path:
        path = self.tmp / name
        path.write_text(text, encoding="utf-8")
        return path

    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [*CLI, *args],
            cwd=ROOT,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )


class CliBlackBoxTests(CliCase):
    def test_help_lists_three_commands(self) -> None:
        result = self.cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for word in ("doctor", "check", "run"):
            self.assertIn(word, result.stdout)

    def test_doctor_json_contract(self) -> None:
        result = self.cli("doctor", "--json")
        self.assertIn(result.returncode, (0, 4), result.stderr)
        snap = json.loads(result.stdout)
        self.assertEqual(set(snap), {"python", "gxx", "storage"})
        self.assertEqual(snap["python"]["version"], sys.version.split()[0])
        self.assertEqual(snap["python"]["executable"], sys.executable)
        self.assertTrue(snap["storage"]["ok"])
        self.assertEqual(result.returncode, 0 if (snap["gxx"]["executable"] and snap["gxx"]["version"] and snap["storage"]["ok"]) else 4)

    def test_doctor_human_output(self) -> None:
        result = self.cli("doctor")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("X 主体 v0 · doctor", result.stdout)
        self.assertIn("READY", result.stdout)

    def test_check_headed_json_and_human(self) -> None:
        result = self.cli("check", str(ROOT / "examples" / "parity_headed.x"), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        info = json.loads(result.stdout)
        self.assertEqual((info["kind"], info["mode"], info["extension"], info["implemented"]), ("source", "headed", ".x", True))
        human = self.cli("check", str(ROOT / "examples" / "parity_headed.x"))
        self.assertEqual(human.returncode, 0, human.stderr)
        self.assertIn("headed（有头 C 风格", human.stdout)
        self.assertIn("X0 主体可以运行", human.stdout)

    def test_check_classifies_but_does_not_run_reserved(self) -> None:
        for name, kind in (("lib.xc", "library"), ("ext.xd", "extension"), ("app.exe", "package"), ("app.apk", "package")):
            p = self.write(name, "")
            with self.subTest(name=name):
                result = self.cli("check", str(p), "--json")
                self.assertEqual(result.returncode, 0, result.stderr)
                info = json.loads(result.stdout)
                self.assertEqual((info["kind"], info["implemented"]), (kind, False))

    def test_check_missing_mode_header_exit_2(self) -> None:
        p = self.write("forgot.x", "print('x')\n")
        result = self.cli("check", str(p))
        self.assertEqual(result.returncode, 2)
        self.assertIn("显式模式头", result.stderr)

    def test_check_unknown_extension_exit_2(self) -> None:
        p = self.write("wrong.py", "print('x')\n")
        result = self.cli("check", str(p))
        self.assertEqual(result.returncode, 2)
        self.assertIn("不允许的 X 文件类型 .py", result.stderr)

    def test_run_headless_parity_example(self) -> None:
        result = self.cli("run", str(ROOT / "examples" / "parity_headless.x"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "X parity: 5")

    def test_run_headless_forwards_arguments_after_double_dash(self) -> None:
        p = self.write(
            "args.x",
            "#x headless\nimport sys\nprint('|'.join(sys.argv[1:]))\n",
        )
        result = self.cli("run", str(p), "--", "--flag", "two words")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "--flag|two words")

    def test_run_propagates_program_exit_code(self) -> None:
        p = self.write("exit7.x", "#x headless\nraise SystemExit(7)\n")
        result = self.cli("run", str(p))
        self.assertEqual(result.returncode, 7)

    def test_run_reserved_exit_3(self) -> None:
        for name, fragment in (("lib.xc", "尚未实现库加载器"), ("ext.xd", "尚未实现扩展加载器"), ("app.apk", "不是可由 x run 执行")):
            p = self.write(name, "")
            with self.subTest(name=name):
                result = self.cli("run", str(p))
                self.assertEqual(result.returncode, 3)
                self.assertIn(fragment, result.stderr)

    def test_run_missing_file_exit_2(self) -> None:
        result = self.cli("run", str(self.tmp / "missing.x"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("文件不存在", result.stderr)

    @unittest.skipIf(GXX is None, "本机没有 g++，跳过真实 headed 编译")
    def test_run_headed_parity_example(self) -> None:
        result = self.cli("run", str(ROOT / "examples" / "parity_headed.x"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "X parity: 5")

    @unittest.skipIf(GXX is None, "本机没有 g++，跳过真实 headed 编译")
    def test_two_modes_are_behaviorally_parallel_on_the_example(self) -> None:
        headed = self.cli("run", str(ROOT / "examples" / "parity_headed.x"))
        headless = self.cli("run", str(ROOT / "examples" / "parity_headless.x"))
        self.assertEqual(headed.returncode, 0, headed.stderr)
        self.assertEqual(headless.returncode, 0, headless.stderr)
        self.assertEqual(headed.stdout.strip(), headless.stdout.strip())

    @unittest.skipIf(GXX is None, "本机没有 g++，跳过真实 headed 编译")
    def test_headed_compile_error_exit_1_without_python_traceback(self) -> None:
        p = self.write("bad.x", "#x headed\nint main(void) { not valid C++ here }\n")
        result = self.cli("run", str(p))
        self.assertEqual(result.returncode, 1)
        self.assertIn("g++ 编译失败", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class CliInProcessTests(CliCase):
    def test_missing_gxx_is_reported_as_environment_error_exit_4(self) -> None:
        module = load_cli_module()
        if GXX is None:
            self.skipTest("本机没有 g++")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(xcore, "find_gxx", return_value=None), mock.patch.object(
            sys, "argv", ["x"]
        ), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = module.main(["run", str(ROOT / "examples" / "parity_headed.x")])
        self.assertEqual(code, 4)
        self.assertIn("找不到 g++", err.getvalue())

    def test_doctor_reports_not_ready_when_gxx_missing(self) -> None:
        module = load_cli_module()
        if GXX is None:
            self.skipTest("本机没有 g++")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(xcore, "find_gxx", return_value=None), mock.patch.object(
            sys, "argv", ["x"]
        ), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = module.main(["doctor", "--json"])
        self.assertEqual(code, 4)
        snap = json.loads(out.getvalue())
        self.assertIsNone(snap["gxx"]["executable"])


if __name__ == "__main__":
    unittest.main()
