"""Three-language X Studio helpers: X, native C/Python compatibility, hosts.

X uses its owned front end and native backend.  A small, explicit C11 and
Python source subset can also lower through the shared typed IR to the same
native backend.  Sources outside those subsets retain the documented borrowed
GCC / CPython route.  C++ compatibility is not promised by this module.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

from xcf.diagnostics import DiagnosticError

from .frozen_host import is_frozen_app, python_argv
from .proc import run_clean

X, C, PYTHON = "X", "C", "Python"
LANGUAGES = (X, C, PYTHON)

C_SOURCE_TEMPLATE = (
    "/* X Studio · C11 原生兼容首片（字符串输出子集） */\n"
    "#include <stdio.h>\n\n"
    "int main(void) {\n"
    '    printf("Hello from C in X Studio!\\n");\n'
    "    return 0;\n"
    "}\n"
)
PYTHON_SOURCE_TEMPLATE = (
    "# X Studio · Python 原生兼容首片（不嵌入 CPython）\n"
    'print("Hello from Python in X Studio!")\n'
)

_X_WORDS = (
    "dif ifs if elif else while for break continue ruturn printif str len true True false False "
    "and or not "
    "uibox int scunif ifinput andifs loint float floats double list afts ifos rootos"
).split()
_C_KEYWORDS = (
    "auto break case char const continue default do double else enum extern "
    "float for goto if inline int long register restrict return short signed "
    "sizeof static struct switch typedef union unsigned void volatile while"
).split()
_C_BUILTINS = (
    "printf puts putchar getchar scanf malloc calloc realloc free strlen "
    "strcpy strcmp memcpy memset fopen fclose fgets fprintf"
).split()
_PY_KEYWORDS = (
    "False None True and as assert async await break class continue def del "
    "elif else except finally for from global if import in is lambda "
    "nonlocal not or pass raise return try while with yield match case"
).split()
_PY_BUILTINS = (
    "print input len range str int float bool list dict set tuple open "
    "enumerate zip sum min max abs sorted reversed map filter type isinstance "
    "Exception ValueError RuntimeError"
).split()


class HostToolError(RuntimeError):
    """A borrowed C/Python tool failed or was unavailable."""


@dataclass(frozen=True, slots=True)
class HostOutcome:
    language: str
    action: str
    path: Path
    compile_seconds: float
    total_seconds: float
    returncode: int | None = None
    stdout: bytes = b""
    stderr: bytes = b""
    native: bool = False


@dataclass(frozen=True, slots=True)
class HostDependency:
    """Result of an honest probe of a borrowed C/Python host tool."""

    language: str
    tool: str
    available: bool
    executable: str = ""
    version: str = ""
    detail: str = ""


DEFAULT_GCC = r"D:\Dev\C-MSYS\ucrt64\bin\gcc.exe"
MINIMUM_PYTHON = (3, 10)


def language_for_name(name: str) -> str:
    suffix = Path(name).suffix.lower()
    if suffix == ".c":
        return C
    if suffix == ".py":
        return PYTHON
    return X


def extension(language: str) -> str:
    return {X: ".x", C: ".c", PYTHON: ".py"}[language]


def template(language: str) -> str:
    return {C: C_SOURCE_TEMPLATE, PYTHON: PYTHON_SOURCE_TEMPLATE}.get(language, "")


def badge(language: str) -> str:
    if language == C:
        return "● C11 · GCC 借用后端"
    if language == PYTHON:
        return "● Python · CPython 借用运行时"
    return ""


def native_badge(language: str) -> str:
    """Badge shown only when the active source is inside the native subset."""
    if language == C:
        return "● C11 兼容首片 · 自有原生后端（无 GCC 生成）"
    if language == PYTHON:
        return "● Python 兼容首片 · 原生 x64（产物不运行 CPython）"
    return ""


def _gcc() -> Path:
    override = os.environ.get("XSTUDIO_GCC")
    if override:
        candidate = Path(override)
        if candidate.is_file():
            return candidate
        raise HostToolError(
            f"XSTUDIO_GCC 指向的 GCC 不存在或不是文件：{candidate}"
        )
    candidate = Path(DEFAULT_GCC)
    if candidate.is_file():
        return candidate
    found = shutil.which("gcc")
    if found:
        return Path(found)
    raise HostToolError("未找到 GCC，无法编译 C 文件；C++ 兼容性不在本版保证范围。")


def _python() -> Path:
    if is_frozen_app():
        # The observable host tool is the packaged X Studio executable itself.
        # Its --xstudio-python-host entry reuses the bundled CPython runtime.
        return Path(sys.executable)
    executable = Path(sys.executable) if sys.executable else None
    if executable is None:
        raise HostToolError("没有可用的 CPython 解释器；此构建仅能编辑 Python 源代码。")
    plain = executable.with_name("python.exe")
    candidate = plain if plain.is_file() else executable
    if not candidate.is_file():
        raise HostToolError(
            "未找到 CPython 解释器；此构建仅能编辑 Python 源代码，不能调试或编译。"
        )
    return candidate


def check_host_dependency(language: str) -> HostDependency:
    """Probe one borrowed toolchain without compiling user code.

    A missing or incompatible host tool is reported as data, not raised.
    Editing stays available: only compiling/running needs the borrowed tool.
    """
    if language == C:
        try:
            gcc = _gcc()
        except HostToolError as exc:
            return HostDependency(C, "GCC", False, detail=str(exc))
        try:
            probe = subprocess.run(
                [str(gcc), "--version"], cwd=str(gcc.parent),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=5,
                env=_tool_env(gcc.parent, gcc.parent),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return HostDependency(
                C, "GCC", False, str(gcc), detail=f"GCC 无法启动或版本检查超时：{exc}"
            )
        output = _decode(probe.stdout) or _decode(probe.stderr)
        first_line = next((line.strip() for line in output.splitlines() if line.strip()), "")
        if probe.returncode != 0 or not first_line:
            return HostDependency(
                C, "GCC", False, str(gcc),
                detail=f"GCC 版本检查失败（退出码 {probe.returncode}）；仅可编写 C 源文件。",
            )
        match = re.search(r"(\d+(?:\.\d+)+)\s*$", first_line)
        return HostDependency(C, "GCC", True, str(gcc), match.group(1) if match else first_line)
    if language == PYTHON:
        try:
            python = _python()
        except HostToolError as exc:
            return HostDependency(PYTHON, "CPython", False, detail=str(exc))
        probe_code = (
            "import platform,sys;"
            "print(platform.python_implementation());"
            "print(platform.python_version());"
            "print(sys.version_info.major, sys.version_info.minor)"
        )
        try:
            probe = subprocess.run(
                python_argv("-c", probe_code),
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return HostDependency(
                PYTHON, "CPython", False, str(python), detail=f"CPython 无法启动或版本检查超时：{exc}"
            )
        lines = _decode(probe.stdout).splitlines()
        if probe.returncode != 0 or len(lines) < 3:
            detail = (_decode(probe.stderr) or _decode(probe.stdout)).strip()
            return HostDependency(
                PYTHON, "CPython", False, str(python),
                detail="CPython 版本检查失败" + (f"：{detail}" if detail else "。"),
            )
        implementation, version = lines[0].strip(), lines[1].strip()
        if implementation != "CPython":
            return HostDependency(
                PYTHON, "CPython", False, str(python),
                detail=f"当前解释器是 {implementation or '未知实现'}，不是 CPython；仅可编辑 Python 源文件。",
            )
        try:
            major, minor = (int(part) for part in lines[2].split()[:2])
        except (TypeError, ValueError):
            return HostDependency(
                PYTHON, "CPython", False, str(python), detail="无法识别 CPython 版本；仅可编辑 Python 源文件。"
            )
        if (major, minor) < MINIMUM_PYTHON:
            return HostDependency(
                PYTHON, "CPython", False, str(python),
                detail=f"需要 CPython {MINIMUM_PYTHON[0]}.{MINIMUM_PYTHON[1]}+，当前 {version}；仅可编辑 Python 源文件。",
            )
        return HostDependency(PYTHON, "CPython", True, str(python), version)
    raise HostToolError(f"不是宿主语言：{language}")


def host_dependencies() -> tuple[HostDependency, ...]:
    """Return the live borrowed C/Python dependency report (no caching)."""
    return tuple(check_host_dependency(language) for language in (C, PYTHON))


def _decode(data: bytes | None) -> str:
    return "" if not data else data.decode("utf-8", errors="replace").replace("\r\n", "\n")


def _tool_env(tool_dir: Path, build_dir: Path) -> dict[str, str]:
    """Let borrowed GCC find its own DLLs/helper programs; keep temp in X."""
    env = os.environ.copy()
    path_key = next((k for k in env if k.upper() == "PATH"), "PATH")
    old_path = env.get(path_key, "")
    env[path_key] = str(tool_dir) + (os.pathsep + old_path if old_path else "")
    env["TMP"] = str(build_dir)
    env["TEMP"] = str(build_dir)
    return env


def run_host_action(
    language: str, action: str, text: str, label: str, base_dir: str, build_dir: Path
) -> HostOutcome:
    """Compile (and for ``run`` execute) C or Python using borrowed tools."""
    start = time.perf_counter()
    if language == C:
        gcc = _gcc()                 # fail before writing a temporary source
    elif language == PYTHON:
        python = _python()
    else:
        raise HostToolError(f"不是宿主语言：{language}")
    build_dir.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(label).stem) or "program"
    token = f"{stem}-{os.getpid()}-{time.time_ns()}"
    if language == C:
        source = build_dir / f"{token}.c"
        output = build_dir / f"{token}.exe"
        source.write_text(text, encoding="utf-8", newline="\n")
        try:
            built = run_clean(
                [str(gcc), "-std=c11", "-O0", "-static", "-iquote", str(base_dir),
                 "-o", str(output), str(source)],
                cwd=base_dir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=45, env=_tool_env(gcc.parent, build_dir),
            )
        except subprocess.TimeoutExpired as exc:
            raise HostToolError("GCC 编译超时（45 s），编译器进程树已终止。") from exc
        except OSError as exc:
            raise HostToolError(f"GCC 调用失败：{exc}") from exc
        if built.returncode != 0:
            detail = (_decode(built.stderr) + _decode(built.stdout)).strip()
            raise HostToolError(f"GCC 编译失败（退出码 {built.returncode}）：\n{detail or '<无输出>'}")
        compile_seconds = time.perf_counter() - start
        if action == "build":
            return HostOutcome(C, action, output, compile_seconds, compile_seconds)
        executable = output
    elif language == PYTHON:
        source = build_dir / f"{token}.py"
        source.write_text(text, encoding="utf-8", newline="\n")
        if action == "build":
            try:
                built = run_clean(
                    python_argv("-m", "py_compile", str(source)), cwd=base_dir,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=30,
                )
            except subprocess.TimeoutExpired as exc:
                raise HostToolError("Python 字节码编译超时（30 s），进程树已终止。") from exc
            except OSError as exc:
                raise HostToolError(f"Python 编译失败：{exc}") from exc
            if built.returncode != 0:
                detail = (_decode(built.stderr) + _decode(built.stdout)).strip()
                raise HostToolError(f"Python 编译失败（退出码 {built.returncode}）：\n{detail}")
            elapsed = time.perf_counter() - start
            return HostOutcome(PYTHON, action, source.parent / "__pycache__" /
                               f"{source.stem}.cpython-{sys.version_info.major}{sys.version_info.minor}.pyc",
                               elapsed, elapsed)
        executable = source
        compile_seconds = 0.0

    command = [str(executable)] if language == C else python_argv(str(executable))
    # A saved source is copied to BUILD_DIR so unsaved edits are compiled too.
    # Preserve the original directory as the import/header search origin rather
    # than accidentally treating the temporary snapshot directory as the project.
    run_env = None
    if language == PYTHON:
        run_env = os.environ.copy()
        path_key = next((k for k in run_env if k.upper() == "PYTHONPATH"), "PYTHONPATH")
        previous = run_env.get(path_key, "")
        run_env[path_key] = str(base_dir) + (os.pathsep + previous if previous else "")
    try:
        completed = run_clean(
            command, cwd=base_dir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=12, env=run_env,
        )
    except subprocess.TimeoutExpired as exc:
        raise HostToolError("运行超时（12 s），进程树已终止。") from exc
    except OSError as exc:
        raise HostToolError(f"无法运行工具链产物：{exc}") from exc
    return HostOutcome(language, action, executable, compile_seconds,
                       time.perf_counter() - start, completed.returncode,
                       completed.stdout, completed.stderr)


def native_compatible(language: str, text: str, label: str = "<editor>") -> bool:
    """Whether *text* is inside the explicit native C/Python source subset."""
    if language not in (C, PYTHON):
        return False
    from .native_compat import compatible
    return compatible(language, text, label)


def run_native_action(
    language: str, action: str, text: str, label: str, base_dir: str, build_dir: Path
) -> HostOutcome:
    """Compile a supported C/Python subset directly with the owned backend.

    The C source is not processed by GCC and Python source is not compiled or
    executed by CPython.  The seed interpreter parses the source, then the
    output PE consists only of our x86-64 code and Windows system imports.
    Any source outside the narrow subset raises a DiagnosticError; callers may
    explicitly choose the documented borrowed-host route instead.
    """
    if language not in (C, PYTHON):
        raise HostToolError(f"原生兼容首片只接受 C 或 Python：{language}")
    if action not in ("build", "run"):
        raise HostToolError(f"原生兼容首片不支持动作：{action}")
    from .native_compat import build as build_native_compatible
    start = time.perf_counter()
    build_dir.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(label).stem) or "program"
    token = f"{stem}-{os.getpid()}-{time.time_ns()}-native-compat"
    output = build_dir / f"{token}.exe"
    built = build_native_compatible(language, text, label, output)
    compile_seconds = time.perf_counter() - start
    if action == "build":
        return HostOutcome(language, action, built, compile_seconds, compile_seconds,
                           native=True)
    try:
        completed = run_clean(
            [str(built)], cwd=base_dir, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12,
        )
    except subprocess.TimeoutExpired as exc:
        raise HostToolError("原生兼容程序运行超时（12 s），子进程树已终止。") from exc
    except OSError as exc:
        raise HostToolError(f"无法运行原生兼容产物：{exc}") from exc
    return HostOutcome(language, action, built, compile_seconds,
                       time.perf_counter() - start, completed.returncode,
                       completed.stdout, completed.stderr, native=True)


def run_language_action(
    language: str, action: str, text: str, label: str, base_dir: str, build_dir: Path
) -> HostOutcome:
    """Prefer the native subset; fall back only to an available explicit host.

    A DiagnosticError from the compatibility front end means the source is
    outside that finite subset.  GCC/CPython is never silently substituted for
    a source already inside the native subset.
    """
    native_error: DiagnosticError | None = None
    if language in (C, PYTHON) and action in ("build", "run"):
        try:
            return run_native_action(language, action, text, label, base_dir, build_dir)
        except DiagnosticError as exc:
            native_error = exc
    try:
        return run_host_action(language, action, text, label, base_dir, build_dir)
    except HostToolError as host_error:
        if native_error is not None:
            raise HostToolError(
                f"{host_error}\n原生兼容首片检查：{native_error.render()}"
            ) from host_error
        raise


def completion_words(language: str, source: str = "") -> tuple[str, ...]:
    words: list[str]
    if language == C:
        words = _C_KEYWORDS + _C_BUILTINS
    elif language == PYTHON:
        words = _PY_KEYWORDS + _PY_BUILTINS
    else:
        words = _X_WORDS
    seen = set(words) | set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", source))
    return tuple(sorted(seen, key=lambda w: (len(w), w.lower(), w)))


def completion_candidates(language: str, prefix: str, source: str = "") -> tuple[str, ...]:
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", prefix or "_"):
        return ()
    pool = completion_words(language, source)
    matches = [word for word in pool if word.startswith(prefix)]
    if not prefix.startswith("_"):
        matches = [word for word in matches if word == prefix or not word.startswith("_")]
    return tuple(matches[:80])


def highlight_spans(source: str, language: str) -> list[tuple[str, int, int]]:
    """Small dependency-free highlighter for borrowed C11/Python editors."""
    if language == C:
        literal = r'"(?:\\.|[^"\\\r\n])*"|\'(?:\\.|[^\'\\\r\n])*\'|//[^\r\n]*|/\*[\s\S]*?\*/'
        keywords, builtins = _C_KEYWORDS, _C_BUILTINS
    else:
        literal = r'"""(?:\\.|(?!""").)*"""|\'\'\'(?:\\.|(?!\'\'\').)*\'\'\'|"(?:\\.|[^"\\\r\n])*"|\'(?:\\.|[^\'\\\r\n])*\'|#[^\r\n]*'
        keywords, builtins = _PY_KEYWORDS, _PY_BUILTINS
    result: list[tuple[str, int, int]] = []
    masked = list(source)
    for match in re.finditer(literal, source, re.DOTALL):
        token = match.group(0)
        tag = "comment" if token.startswith(("//", "/*", "#")) else "string"
        result.append((tag, match.start(), match.end()))
        for index in range(match.start(), match.end()):
            if masked[index] != "\n":
                masked[index] = " "
    visible = "".join(masked)
    for tag, words in (("keyword", keywords), ("builtin", builtins)):
        pattern = r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b"
        result.extend((tag, m.start(), m.end()) for m in re.finditer(pattern, visible))
    result.extend(("number", m.start(), m.end()) for m in re.finditer(r"\b\d+(?:\.\d+)?\b", visible))
    result.extend(("operator", m.start(), m.end()) for m in re.finditer(r"==|!=|<=|>=|[+\-*/%=<>]", visible))
    if language == C:
        # Match the X editor's non-background directive style: whole physical
        # preprocessor lines, with strings/comments already masked out.
        result.extend(
            ("mode_header", m.start(), m.end())
            for m in re.finditer(r"(?m)^[ \t]*#[^\r\n]*", visible)
        )
    return result
