"""Three-language X Studio helpers: X, C (C11) and Python.

Only X has an own front end.  C and Python use their host tools as borrowed
development languages; C++ compatibility is not promised by this module.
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

X, C, PYTHON = "X", "C", "Python"
LANGUAGES = (X, C, PYTHON)

C_SOURCE_TEMPLATE = (
    "/* X Studio · C 语言工作模式（C11，借用 GCC） */\n"
    "#include <stdio.h>\n\n"
    "int main(void) {\n"
    '    printf("Hello from C in X Studio!\\n");\n'
    "    return 0;\n"
    "}\n"
)
PYTHON_SOURCE_TEMPLATE = (
    "# X Studio · Python 语言工作模式（借用 CPython）\n"
    'print("Hello from Python in X Studio!")\n'
)

_X_WORDS = (
    "dif ifs if elif else while ruturn printif str uibox int scunif ifinput "
    "andifs loint float floats dabou list afts ifos rootos"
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


def _gcc() -> Path:
    candidate = Path(os.environ.get("XSTUDIO_GCC", r"D:\Dev\C-MSYS\ucrt64\bin\gcc.exe"))
    if candidate.is_file():
        return candidate
    found = shutil.which("gcc")
    if found:
        return Path(found)
    raise HostToolError("未找到 GCC，无法编译 C 文件；C++ 兼容性不在本版保证范围。")


def _python() -> Path:
    executable = Path(sys.executable)
    plain = executable.with_name("python.exe")
    return plain if plain.is_file() else executable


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
    build_dir.mkdir(parents=True, exist_ok=True)
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", Path(label).stem) or "program"
    token = f"{stem}-{os.getpid()}-{time.time_ns()}"
    if language == C:
        source = build_dir / f"{token}.c"
        output = build_dir / f"{token}.exe"
        source.write_text(text, encoding="utf-8", newline="\n")
        try:
            gcc = _gcc()
            built = subprocess.run(
                [str(gcc), "-std=c11", "-O0", "-static", "-o", str(output), str(source)],
                cwd=base_dir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, timeout=45, env=_tool_env(gcc.parent, build_dir),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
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
                built = subprocess.run(
                    [str(_python()), "-B", "-m", "py_compile", str(source)], cwd=base_dir,
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    timeout=30,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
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
    else:
        raise HostToolError(f"不是宿主语言：{language}")

    command = [str(executable)] if language == C else [str(_python()), "-B", "-X", "utf8", str(executable)]
    try:
        completed = subprocess.run(
            command, cwd=base_dir, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, timeout=12,
        )
    except subprocess.TimeoutExpired as exc:
        raise HostToolError("运行超时（12 s），子进程已由驱动程序结束。") from exc
    except OSError as exc:
        raise HostToolError(f"无法运行工具链产物：{exc}") from exc
    return HostOutcome(language, action, executable, compile_seconds,
                       time.perf_counter() - start, completed.returncode,
                       completed.stdout, completed.stderr)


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
    if prefix.startswith("_"):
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
