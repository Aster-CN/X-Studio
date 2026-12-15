"""X 主体 v0 核心的单元测试（标准库；有 g++ 时真编译）。"""

from __future__ import annotations

import hashlib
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
sys.path.insert(0, str(ROOT / "tools"))

import xcore  # noqa: E402
import xdisk  # noqa: E402

_GXX = xcore.find_gxx()


class TempCase(unittest.TestCase):
    def setUp(self) -> None:
        base = ROOT / ".testtmp"
        base.mkdir(parents=True, exist_ok=True)
        self.tmp = base / f"xcore-{uuid.uuid4().hex}"
        self.tmp.mkdir(parents=True, exist_ok=False)

    def tearDown(self) -> None:
        target = self.tmp.resolve()
        allowed = (ROOT / ".testtmp").resolve()
        if not target.is_relative_to(allowed) or target == allowed:
            raise AssertionError(f"拒绝清理不在 .testtmp 下的路径：{target}")
        shutil.rmtree(target, ignore_errors=True)

    def write(self, name: str, text: str, encoding: str = "utf-8") -> Path:
        path = self.tmp / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding=encoding)
        return path


class ModeHeaderTests(TempCase):
    def test_explicit_modes(self) -> None:
        self.assertEqual(xcore.parse_mode("#x headed\nint main() {}\n"), ("headed", 0))
        self.assertEqual(xcore.parse_mode("\n\n#x headless\nprint(1)\n"), ("headless", 2))
        self.assertEqual(xcore.parse_mode("  #x headed  \n"), ("headed", 0))

    def test_no_guessing(self) -> None:
        for bad in ("", "\n\n", "print('hi')\n", "int main() {}\n"):
            with self.subTest(bad=bad):
                with self.assertRaises(xcore.ModeError):
                    xcore.parse_mode(bad)

    def test_unknown_or_wrong_case_mode_rejected(self) -> None:
        for bad in ("#x Headed\n", "#x headed extra\n", "#x unknown\n", "#x\n"):
            with self.subTest(bad=bad):
                with self.assertRaises(xcore.ModeError):
                    xcore.parse_mode(bad)
        self.assertEqual(xcore.parse_mode("#x headed\n#x headless later is just data\n")[0], "headed")

    def test_bom_allowed_and_text_survives(self) -> None:
        p = self.write("bom.x", "#x headless\nprint('你好')\n", encoding="utf-8-sig")
        mode, line, text = xcore.read_source_mode(p)
        self.assertEqual((mode, line), ("headless", 0))
        self.assertIn("print('你好')", text)

    def test_non_utf8_is_rejected(self) -> None:
        p = self.tmp / "gbk.x"
        p.write_bytes("#x headless\n# 中文\n".encode("gbk"))
        with self.assertRaises(xcore.ModeError):
            xcore.classify_file(p)

    def test_headed_payload_preserves_line_numbers_and_comments_directive(self) -> None:
        p = self.write("payload.x", "\n#x headed\n#include <stdio.h>\nint main(void){return 0;}\n")
        payload = xcore.cpp_payload_for_headed(p).decode("utf-8")
        lines = payload.splitlines()
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[0], "")
        self.assertEqual(lines[1], "// #x headed")
        self.assertEqual(lines[2], "#include <stdio.h>")

    def test_payload_rejects_headless(self) -> None:
        p = self.write("py.x", "#x headless\nprint(1)\n")
        with self.assertRaises(xcore.UnsupportedError):
            xcore.cpp_payload_for_headed(p)


class ClassificationTests(TempCase):
    def test_allowed_file_kinds(self) -> None:
        a = self.write("a.x", "#x headless\nprint(1)\n")
        b = self.write("b.xc", "")
        c = self.write("c.xd", "")
        d = self.write("d.exe", "")
        e = self.write("e.apk", "")
        self.assertEqual(xcore.classify_file(a), xcore.SourceInfo(a, "source", "headless", 0))
        self.assertEqual(xcore.classify_file(b).kind, "library")
        self.assertEqual(xcore.classify_file(c).kind, "extension")
        self.assertEqual(xcore.classify_file(d).kind, "package")
        self.assertEqual(xcore.classify_file(e).kind, "package")

    def test_extension_case_is_ignored(self) -> None:
        p = self.write("A.X", "#x headed\nint main(){return 0;}\n")
        self.assertEqual(xcore.classify_file(p).mode, "headed")

    def test_other_extensions_are_not_x(self) -> None:
        for name in ("a.py", "a.cpp", "a.c", "a.h", "a.txt", "noext"):
            p = self.write(name, "text")
            with self.subTest(name=name):
                with self.assertRaises(xcore.XError) as ctx:
                    xcore.classify_file(p)
                self.assertEqual(ctx.exception.exit_code, 2)
                self.assertIn("不允许的 X 文件类型", str(ctx.exception))

    def test_missing_file(self) -> None:
        with self.assertRaises(xcore.XError) as ctx:
            xcore.classify_file(self.tmp / "missing.x")
        self.assertIn("文件不存在", str(ctx.exception))

    def test_info_dict_is_json_ready(self) -> None:
        p = self.write("info.x", "#x headed\nint main(){return 0;}\n")
        info = xcore.classify_file(p).as_dict()
        json.dumps(info, ensure_ascii=False)
        self.assertTrue(info["implemented"])
        self.assertEqual(info["extension"], ".x")
        self.assertEqual(info["mode"], "headed")

    def test_reserved_kinds_are_not_implemented(self) -> None:
        lib = self.write("lib.xc", "")
        ext = self.write("ext.xd", "")
        self.assertFalse(xcore.classify_file(lib).as_dict()["implemented"])
        self.assertFalse(xcore.classify_file(ext).as_dict()["implemented"])


class EnvironmentTests(unittest.TestCase):
    def test_find_gxx_override(self) -> None:
        if _GXX is None:
            self.skipTest("本机没有 g++")
        self.assertEqual(xcore.find_gxx({"X_GXX": str(_GXX)}), _GXX)

    def test_find_gxx_none_when_all_missing(self) -> None:
        with mock.patch.object(xcore.shutil, "which", return_value=None), mock.patch.object(
            xcore, "DEFAULT_GXX", Path("Z:/definitely/missing/g++.exe")
        ):
            self.assertIsNone(xcore.find_gxx({}))

    def test_invalid_explicit_gxx_is_environment_error(self) -> None:
        p = Path(ROOT / "examples" / "parity_headed.x")
        with self.assertRaises(xcore.EnvironmentIssue) as ctx:
            xcore.compile_headed(p, gxx=Path("Z:/missing/g++.exe"))
        self.assertEqual(ctx.exception.exit_code, 4)

    def test_doctor_snapshot_is_read_only_and_complete(self) -> None:
        snap = xcore.doctor_snapshot()
        self.assertIn("version", snap["python"])
        self.assertIn("executable", snap["gxx"])
        self.assertTrue(snap["storage"]["ok"])
        self.assertIn("used_bytes", snap["storage"])
        json.dumps(snap, ensure_ascii=False)


class GuardTests(TempCase):
    def test_blocked_guard_writes_nothing(self) -> None:
        p = self.write("blocked.x", "#x headed\nint main(void){return 0;}\n")
        build_dir = self.tmp / "blocked-build"
        refused = {
            "ok": False,
            "floor_ok": False,
            "baseline_ok": True,
            "reasons": ["hard floor (L0) breach"],
            "free_bytes": 0,
            "used_bytes": 0,
        }
        with mock.patch.object(xcore.xdisk, "evaluate", return_value=refused):
            with self.assertRaises(xcore.GuardError) as ctx:
                xcore.compile_headed(p, build_root=build_dir)
        self.assertEqual(ctx.exception.exit_code, 4)
        self.assertIn("未写入构建产物", str(ctx.exception))
        self.assertFalse(build_dir.exists())

    def test_preflight_reserves_at_least_64mib(self) -> None:
        fake = mock.Mock(free=10**15, used=0, total=10**15)
        with mock.patch.object(xcore.shutil, "disk_usage", return_value=fake), mock.patch.object(
            xcore.xdisk, "evaluate", wraps=xdisk.evaluate
        ) as evaluate:
            guard = xcore.preflight_build(100)
        self.assertEqual(guard["need_bytes"], 64 * 1024 * 1024)
        self.assertEqual(evaluate.call_args.kwargs["need_bytes"], 64 * 1024 * 1024)


@unittest.skipIf(_GXX is None, "本机没有 g++，跳过需要真实编译的用例")
class HeadedBuildTests(TempCase):
    def build(self, source: str, name: str = "app.x", **kwargs):
        p = self.write(name, source)
        return xcore.compile_headed(p, build_root=self.tmp / "build", **kwargs)

    def run_exe(self, exe: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(exe)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30
        )

    def test_compile_and_run_headed(self) -> None:
        source = (
            "#x headed\n"
            "#include <stdio.h>\n"
            "int add(int a, int b) { return a + b; }\n"
            "int main(void) { printf(\"sum=%d\\n\", add(20, 22)); return 0; }\n"
        )
        result = self.build(source)
        self.assertTrue(result.rebuilt)
        self.assertEqual(result.path.suffix, ".exe")
        self.assertTrue(result.path.is_file())
        self.assertTrue(result.path.resolve().is_relative_to(self.tmp.resolve()))
        self.assertEqual(self.run_exe(result.path).stdout.strip(), "sum=42")

        manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["mode"], "headed")
        self.assertEqual(manifest["host"], "g++ C++20")
        self.assertEqual(manifest["output_sha256"], hashlib.sha256(result.path.read_bytes()).hexdigest())
        self.assertEqual(manifest["source_sha256"], hashlib.sha256((self.tmp / "app.x").read_bytes()).hexdigest())
        self.assertEqual(manifest["key"], result.key)
        self.assertEqual(manifest["compiler_version"], result.compiler_version)

    def test_second_build_is_cache_hit(self) -> None:
        source = "#x headed\n#include <stdio.h>\nint main(void){printf(\"cache\\n\");return 0;}\n"
        first = self.build(source)
        before = first.path.stat().st_mtime_ns
        second = xcore.compile_headed(self.tmp / "app.x", build_root=self.tmp / "build")
        self.assertFalse(second.rebuilt)
        self.assertEqual(first.path, second.path)
        self.assertEqual(first.path.stat().st_mtime_ns, before)
        self.assertEqual(self.run_exe(second.path).stdout.strip(), "cache")

    def test_changed_source_rebuilds_and_output_changes(self) -> None:
        first = self.build("#x headed\n#include <stdio.h>\nint main(void){printf(\"v1\\n\");return 0;}\n")
        self.assertEqual(self.run_exe(first.path).stdout.strip(), "v1")
        (self.tmp / "app.x").write_text(
            "#x headed\n#include <stdio.h>\nint main(void){printf(\"v2\\n\");return 0;}\n",
            encoding="utf-8",
        )
        second = xcore.compile_headed(self.tmp / "app.x", build_root=self.tmp / "build")
        self.assertTrue(second.rebuilt)
        self.assertNotEqual(first.path, second.path)
        self.assertEqual(self.run_exe(second.path).stdout.strip(), "v2")

    def test_tampered_exe_is_detected_and_rebuilt(self) -> None:
        first = self.build("#x headed\n#include <stdio.h>\nint main(void){printf(\"ok\\n\");return 0;}\n")
        first.path.write_bytes(b"tampered")
        second = xcore.compile_headed(self.tmp / "app.x", build_root=self.tmp / "build")
        self.assertTrue(second.rebuilt)
        self.assertEqual(self.run_exe(second.path).stdout.strip(), "ok")

    def test_tampered_manifest_forces_rebuild(self) -> None:
        first = self.build("#x headed\n#include <stdio.h>\nint main(void){printf(\"m\\n\");return 0;}\n")
        manifest = json.loads(first.manifest_path.read_text(encoding="utf-8"))
        manifest["compiler_version"] = "forged"
        first.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        second = xcore.compile_headed(self.tmp / "app.x", build_root=self.tmp / "build")
        self.assertTrue(second.rebuilt)
        self.assertEqual(self.run_exe(second.path).stdout.strip(), "m")

    def test_compile_failure_is_clean(self) -> None:
        p = self.write("bad.x", "#x headed\nint main(void) { this is not C++ }\n")
        build_dir = self.tmp / "build"
        with self.assertRaises(xcore.BuildError) as ctx:
            xcore.compile_headed(p, build_root=build_dir)
        self.assertEqual(ctx.exception.exit_code, 1)
        self.assertIn("g++ 编译失败", str(ctx.exception))
        self.assertEqual(list(build_dir.glob("*.exe")), [])
        self.assertEqual(list(build_dir.glob("*.json")), [])

    def test_compile_failure_after_success_keeps_old_exe_and_manifest(self) -> None:
        first = self.build("#x headed\nint main(void){return 0;}\n")
        old_exe_hash = hashlib.sha256(first.path.read_bytes()).hexdigest()
        (self.tmp / "app.x").write_text("#x headed\nint main(void) { syntax error }\n", encoding="utf-8")
        with self.assertRaises(xcore.BuildError):
            xcore.compile_headed(self.tmp / "app.x", build_root=self.tmp / "build")
        self.assertEqual(hashlib.sha256(first.path.read_bytes()).hexdigest(), old_exe_hash)
        self.assertTrue(first.manifest_path.is_file())

    def test_build_env_puts_compiler_dir_on_path(self) -> None:
        # 回归：没有把 g++ 的 bin 放进 PATH 时，cc1plus/as 找不到，g++ 无输出地退出 1。
        result = self.build("#x headed\nint main(void){return 0;}\n")
        self.assertTrue(result.path.is_file())

    def test_headed_run_propagates_exit_code(self) -> None:
        p = self.write("exit7.x", "#x headed\nint main(void){return 7;}\n")
        result = xcore.run_source(p, build_root=self.tmp / "build")
        self.assertEqual(result.exit_code, 7)
        self.assertIsNotNone(result.build)
        self.assertEqual(result.info.mode, "headed")


class RunSourceTests(TempCase):
    def test_headless_runs_via_cpython_and_propagates_exit(self) -> None:
        p = self.write("exit7.x", "#x headless\nraise SystemExit(7)\n")
        result = xcore.run_source(p)
        self.assertEqual(result.exit_code, 7)
        self.assertIsNone(result.build)
        self.assertEqual(result.info.mode, "headless")

    def test_reserved_files_fail_with_exit_3(self) -> None:
        for name, fragment in (("lib.xc", "尚未实现库加载器"), ("ext.xd", "尚未实现扩展加载器"), ("app.exe", "不是可由 x run 执行")):
            p = self.write(name, "")
            with self.subTest(name=name):
                with self.assertRaises(xcore.UnsupportedError) as ctx:
                    xcore.run_source(p)
                self.assertEqual(ctx.exception.exit_code, 3)
                self.assertIn(fragment, str(ctx.exception))

    def test_headed_run_requires_headed_source(self) -> None:
        p = self.write("headless.x", "#x headless\nprint(1)\n")
        if _GXX is None:
            self.skipTest("本机没有 g++")
        with self.assertRaises(xcore.UnsupportedError):
            xcore.compile_headed(p, build_root=self.tmp / "build")


if __name__ == "__main__":
    unittest.main()
