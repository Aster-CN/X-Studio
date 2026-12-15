"""X 主体 v0（托管阶段）的可测试核心。

这一层不解析新的 X 语法，也不假装自己是原生编译器：
- `.x` 的第一个非空行必须显式声明模式：`#x headed` 或 `#x headless`；
- headed（有头 C 风格）交给 g++，按 C++20 宿主编译成仓库内的 `.exe` 缓存；
- headless（无头 py 风格）交给 CPython 3.14 宿主执行；
- `.xc`（库）与 `.xd`（扩展/兼容模块）只保留身份，加载器尚未实现；
- 编译前先过 xdisk 存储预检；每次构建留下可核验的 manifest（血统）。

宿主实现本身是 Python 标准库脚本，不属于 X 语言源码。
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping, Sequence

import xdisk


ROOT = Path(__file__).resolve().parents[1]
BUILD_DIR = ROOT / ".xbuild"
MANIFEST_VERSION = 1
DEFAULT_GXX = Path(r"D:\Dev\C-MSYS\ucrt64\bin\g++.exe")
BASE_FLAGS = ("-std=c++20", "-O2", "-Wall", "-Wextra")
MIN_BUILD_RESERVE = 64 * 1024 * 1024  # 预检为 g++ 临时文件与产物预留 64 MiB

KIND_SOURCE = "source"
KIND_LIBRARY = "library"
KIND_EXTENSION = "extension"
KIND_PACKAGE = "package"

ALLOWED_EXTENSIONS = (".x", ".xc", ".xd", ".exe", ".apk")


class XError(Exception):
    """带稳定 CLI 退出码的 X 错误。"""

    exit_code = 2


class ModeError(XError):
    """源文件缺少或写错了显式模式头。"""


class UnsupportedError(XError):
    exit_code = 3


class EnvironmentIssue(XError):
    exit_code = 4


class GuardError(XError):
    exit_code = 4


class BuildError(XError):
    exit_code = 1


@dataclass(frozen=True)
class SourceInfo:
    path: Path
    kind: str
    mode: str | None = None
    directive_line: int | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path.resolve()),
            "extension": self.path.suffix.lower(),
            "kind": self.kind,
            "mode": self.mode,
            "directive_line": self.directive_line,
            "implemented": self.kind == KIND_SOURCE,
        }


@dataclass(frozen=True)
class BuildResult:
    path: Path
    manifest_path: Path
    key: str
    rebuilt: bool
    compiler: str
    compiler_version: str
    warnings: str = ""


@dataclass(frozen=True)
class RunResult:
    exit_code: int
    info: SourceInfo
    build: BuildResult | None = None


def parse_mode(text: str) -> tuple[str, int]:
    """返回 (mode, 从 0 开始的行号)。模式只看第一个非空行，不猜。"""
    for index, line in enumerate(text.splitlines()):
        if not line.strip():
            continue
        token = line.strip()
        if token in ("#x headed", "#x headless"):
            return token.split()[1], index
        if token.startswith("#x "):
            raise ModeError(
                f"未知模式 {token!r}；只接受 `#x headed` 或 `#x headless`"
            )
        raise ModeError(
            "第一个非空行必须是显式模式头 `#x headed` 或 `#x headless`，"
            f"实际是 {token[:60]!r}"
        )
    raise ModeError("空文件：第一个非空行必须是 `#x headed` 或 `#x headless`")


def _read_source_text(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ModeError(f"X 源文件必须是 UTF-8 编码：{path}（{exc}）") from exc


def read_source_mode(path: Path) -> tuple[str, int, str]:
    text = _read_source_text(Path(path))
    mode, line = parse_mode(text)
    return mode, line, text


def classify_file(path: str | os.PathLike[str]) -> SourceInfo:
    """按用户规定的扩展名分类。模式不靠内容猜测。"""
    p = Path(path)
    if not p.exists():
        raise XError(f"文件不存在：{p}")
    if not p.is_file():
        raise XError(f"不是普通文件：{p}")
    ext = p.suffix.lower()
    if ext == ".x":
        mode, line, _ = read_source_mode(p)
        return SourceInfo(p, KIND_SOURCE, mode=mode, directive_line=line)
    if ext == ".xc":
        return SourceInfo(p, KIND_LIBRARY)
    if ext == ".xd":
        return SourceInfo(p, KIND_EXTENSION)
    if ext in (".exe", ".apk"):
        return SourceInfo(p, KIND_PACKAGE)
    raise XError(
        f"不允许的 X 文件类型 {ext or '(无扩展名)'}：只承认 "
        ".x 源码 / .xc 库 / .xd 扩展与兼容模块 / .exe、.apk 打包输出"
    )


def cpp_payload_for_headed(path: Path) -> bytes:
    """把模式头行变成 C++ 行注释，保留行号，供 g++ 从 stdin 读取。"""
    mode, line, text = read_source_mode(path)
    if mode != "headed":
        raise UnsupportedError(f"不是 headed 源文件：{path}")
    lines = text.splitlines(keepends=True)
    original = lines[line]
    newline = "\r\n" if original.endswith("\r\n") else "\n" if original.endswith("\n") else "\n"
    lines[line] = "// " + original.strip() + newline
    return "".join(lines).encode("utf-8")


def find_gxx(env: Mapping[str, str] | None = None) -> Path | None:
    env = os.environ if env is None else env
    candidates: list[str] = []
    override = env.get("X_GXX")
    if override:
        candidates.append(override)
    on_path = shutil.which("g++")
    if on_path:
        candidates.append(on_path)
    candidates.append(str(DEFAULT_GXX))
    for candidate in candidates:
        p = Path(candidate)
        if p.is_file():
            return p
    return None


def compiler_version(gxx: Path) -> str:
    try:
        proc = subprocess.run(
            [str(gxx), "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise EnvironmentIssue(f"无法运行 g++ {gxx}：{exc}") from exc
    if proc.returncode != 0:
        raise EnvironmentIssue(f"g++ --version 失败（退出码 {proc.returncode}）：{proc.stderr.strip()}")
    for line in proc.stdout.splitlines():
        if line.strip():
            return line.strip()
    raise EnvironmentIssue(f"g++ --version 没有输出版本行：{gxx}")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def preflight_build(source_size: int) -> dict[str, Any]:
    """只读预检：任何编译写入前都要通过 L0 硬底线与 L1 基线。"""
    need = max(MIN_BUILD_RESERVE, int(source_size) * 64)
    try:
        usage = shutil.disk_usage(str(ROOT.anchor or ROOT))
    except OSError as exc:
        raise EnvironmentIssue(f"无法读取 D 盘剩余空间：{exc}") from exc
    result = xdisk.evaluate(
        free_bytes=int(usage.free),
        used_bytes=xdisk.dir_size(ROOT),
        need_bytes=need,
        experiment=False,
    )
    if not result["ok"]:
        detail = "；".join(result["reasons"]) or "未知原因"
        raise GuardError(
            f"存储预检未通过（需预留 {need:,} B）：{detail}。停止编译，未写入构建产物。"
        )
    return {
        "need_bytes": need,
        "free_bytes": result["free_bytes"],
        "used_bytes": result["used_bytes"],
    }


def _read_manifest(path: Path) -> dict[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def _cache_hit(
    *,
    manifest_path: Path,
    exe: Path,
    key: str,
    source_sha256: str,
    gxx: Path,
    version: str,
) -> bool:
    if not exe.is_file():
        return False
    manifest = _read_manifest(manifest_path)
    if manifest is None:
        return False
    expected = {
        "manifest_version": MANIFEST_VERSION,
        "key": key,
        "source_sha256": source_sha256,
        "compiler": str(gxx.resolve()),
        "compiler_version": version,
        "flags": list(BASE_FLAGS),
        "output": exe.name,
    }
    if any(manifest.get(k) != v for k, v in expected.items()):
        return False
    recorded_hash = manifest.get("output_sha256")
    if not isinstance(recorded_hash, str):
        return False
    try:
        return _sha256_file(exe) == recorded_hash
    except OSError:
        return False


def compile_headed(
    path: str | os.PathLike[str],
    *,
    gxx: str | os.PathLike[str] | None = None,
    build_root: str | os.PathLike[str] | None = None,
    env: Mapping[str, str] | None = None,
) -> BuildResult:
    """编译 headed `.x` 为缓存 `.exe`；源码、编译器或产物变化时重建。"""
    p = Path(path)
    info = classify_file(p)
    if info.kind != KIND_SOURCE or info.mode != "headed":
        raise UnsupportedError(
            f"compile_headed 只接受 `#x headed` 的 .x 源文件：{p}（实际 {info.kind}/{info.mode}）"
        )

    payload = cpp_payload_for_headed(p)
    raw = p.read_bytes()
    source_sha256 = hashlib.sha256(raw).hexdigest()

    if gxx is None:
        found = find_gxx(env)
        if found is None:
            raise EnvironmentIssue(
                "找不到 g++；请把 g++ 放进 PATH 或设置 X_GXX（本机默认位置 "
                f"{DEFAULT_GXX}）"
            )
        gxx_path = found
    else:
        gxx_path = Path(gxx)
        if not gxx_path.is_file():
            raise EnvironmentIssue(f"X_GXX/gxx 不是文件：{gxx_path}")

    guard = preflight_build(len(raw))
    version = compiler_version(gxx_path)
    gxx_abs = gxx_path.resolve()
    material = json.dumps(
        {
            "flags": list(BASE_FLAGS),
            "compiler": str(gxx_abs),
            "compiler_version": version,
            "source_sha256": source_sha256,
        },
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")
    key = hashlib.sha256(material).hexdigest()

    build_dir = Path(build_root) if build_root is not None else BUILD_DIR
    build_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = build_dir / "tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)
    exe = build_dir / f"{p.stem}-{key[:12]}.exe"
    manifest_path = exe.with_suffix(".json")

    if _cache_hit(
        manifest_path=manifest_path,
        exe=exe,
        key=key,
        source_sha256=source_sha256,
        gxx=gxx_abs,
        version=version,
    ):
        return BuildResult(
            path=exe,
            manifest_path=manifest_path,
            key=key,
            rebuilt=False,
            compiler=str(gxx_abs),
            compiler_version=version,
        )

    tmp_exe = build_dir / f".{p.stem}-{key[:12]}-{os.getpid()}.tmp.exe"
    child_env = os.environ.copy() if env is None else dict(env)
    # MSYS2 g++ 的 cc1plus/as/ld 依赖自己的 bin 目录；仅知道 g++.exe 的绝对路径还不够。
    # 把编译器目录放到子进程 PATH 前面（本机实测：不这样做时 g++ 无输出、退出码 1）。
    path_key = next((k for k in child_env if k.upper() == "PATH"), "PATH")
    old_path = child_env.get(path_key, "")
    child_env[path_key] = str(gxx_abs.parent) + (os.pathsep + old_path if old_path else "")
    # g++ 的临时文件留在 X 自己的构建目录里，不落系统盘。
    child_env["TMP"] = str(temp_dir)
    child_env["TEMP"] = str(temp_dir)
    command = [
        str(gxx_abs),
        *BASE_FLAGS,
        "-x",
        "c++",
        "-I",
        str(p.resolve().parent),
        "-o",
        str(tmp_exe),
        "-",
    ]
    warnings = ""
    try:
        try:
            tmp_exe.unlink(missing_ok=True)
        except OSError as exc:
            raise EnvironmentIssue(f"无法准备构建临时输出 {tmp_exe}：{exc}") from exc
        try:
            proc = subprocess.run(
                command,
                input=payload,
                capture_output=True,
                env=child_env,
                timeout=180,
                cwd=str(p.resolve().parent),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise BuildError(f"无法完成 g++ 调用：{exc}") from exc
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        stdout = proc.stdout.decode("utf-8", errors="replace").strip()
        if proc.returncode != 0:
            detail = stderr or stdout or "(编译器没有输出)"
            raise BuildError(
                f"g++ 编译失败（退出码 {proc.returncode}）：{p}\n{detail}"
            )
        warnings = stderr
        os.replace(tmp_exe, exe)
    finally:
        try:
            tmp_exe.unlink(missing_ok=True)
        except OSError:
            pass

    output_sha256 = _sha256_file(exe)
    manifest = {
        "manifest_version": MANIFEST_VERSION,
        "key": key,
        "source": str(p.resolve()),
        "source_sha256": source_sha256,
        "compiler": str(gxx_abs),
        "compiler_version": version,
        "flags": list(BASE_FLAGS),
        "output": exe.name,
        "output_sha256": output_sha256,
        "mode": "headed",
        "host": "g++ C++20",
        "reserve": guard,
        "built_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    temp_manifest = build_dir / f".{exe.name}.{os.getpid()}.manifest.tmp"
    try:
        temp_manifest.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        os.replace(temp_manifest, manifest_path)
    finally:
        try:
            temp_manifest.unlink(missing_ok=True)
        except OSError:
            pass

    return BuildResult(
        path=exe,
        manifest_path=manifest_path,
        key=key,
        rebuilt=True,
        compiler=str(gxx_abs),
        compiler_version=version,
        warnings=warnings,
    )


def run_source(
    path: str | os.PathLike[str],
    args: Sequence[str] = (),
    *,
    gxx: str | os.PathLike[str] | None = None,
    build_root: str | os.PathLike[str] | None = None,
) -> RunResult:
    """运行 `.x`：有头由 g++ 编成 exe 后执行，无头由 CPython 执行。"""
    info = classify_file(path)
    if info.kind == KIND_LIBRARY:
        raise UnsupportedError(
            "`.xc` 是库文件；X0 主体只保留命名与分类，尚未实现库加载器"
        )
    if info.kind == KIND_EXTENSION:
        raise UnsupportedError(
            "`.xd` 是扩展/兼容模块；X0 主体只保留命名与分类，尚未实现扩展加载器"
        )
    if info.kind == KIND_PACKAGE:
        raise UnsupportedError("`.exe`/`.apk` 是打包输出，不是可由 x run 执行的源文件")

    argv = [str(a) for a in args]
    if info.mode == "headless":
        try:
            proc = subprocess.run([sys.executable, str(info.path.resolve()), *argv])
        except OSError as exc:
            raise EnvironmentIssue(f"无法启动 CPython：{exc}") from exc
        return RunResult(exit_code=int(proc.returncode), info=info)

    build = compile_headed(info.path, gxx=gxx, build_root=build_root)
    try:
        proc = subprocess.run([str(build.path), *argv])
    except OSError as exc:
        raise EnvironmentIssue(f"无法启动已编译的 .exe：{exc}") from exc
    return RunResult(exit_code=int(proc.returncode), info=info, build=build)


def doctor_snapshot() -> dict[str, Any]:
    """只读环境与存储快照（doctor 命令和测试使用）。"""
    gxx = find_gxx()
    version: str | None = None
    error: str | None = None
    if gxx is not None:
        try:
            version = compiler_version(gxx)
        except XError as exc:
            error = str(exc)
    usage = shutil.disk_usage(str(ROOT.anchor or ROOT))
    guard = xdisk.evaluate(
        free_bytes=int(usage.free),
        used_bytes=xdisk.dir_size(ROOT),
        need_bytes=0,
        experiment=False,
    )
    return {
        "python": {"executable": sys.executable, "version": platform.python_version()},
        "gxx": {
            "executable": str(gxx) if gxx is not None else None,
            "version": version,
            "error": error,
        },
        "storage": {
            **guard,
            "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        },
    }
