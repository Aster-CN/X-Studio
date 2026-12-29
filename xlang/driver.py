"""Front-end pipeline and backend-injected build driver for X v0.1.1."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from xcf.diagnostics import DiagnosticError, Diagnostic, SourceSpan, error

from .ir import IRModule
from .lower import lower
from .parser import Parser
from .sema import analyze

if TYPE_CHECKING:
    from .backends.base import Backend


@dataclass(frozen=True)
class BuildResult:
    source: Path
    output: Path
    bytes: int
    uses_gui: bool
    backend: str


class Compiler:
    """Own front end plus one injected backend consuming ``IRModule`` only."""

    def __init__(self, backend: "Backend | None" = None) -> None:
        if backend is None:
            from .backends.native import NativeBackend
            backend = NativeBackend()
        self.backend = backend

    def frontend(self, text: str, source: str = "<memory>") -> IRModule:
        try:
            program = Parser(text, source).parse()
            model = analyze(program)
            return lower(program, model)
        except RecursionError:
            # Pathological but valid-looking input (e.g. a flat 1200-term
            # addition tree) can exhaust Python's recursive semantic walk.
            # It is user source, never an interpreter traceback.
            raise error(
                "XV2014",
                "表达式过于庞大或嵌套过深，超过编译器的安全递归上限；请拆分为多条赋值语句",
                SourceSpan(source, 1, 1),
            ) from None

    def emit(self, module: IRModule) -> str:
        return self.backend.emit(module)

    def build_ir(self, module: IRModule, output: str | Path) -> Path:
        return self.backend.build(module, output)

    def build_text(self, text: str, source: str, output: str | Path) -> BuildResult:
        module = self.frontend(text, source)
        built = self.build_ir(module, output)
        return BuildResult(
            source=Path(source), output=built.resolve(), bytes=built.stat().st_size,
            uses_gui=module.uses_gui, backend=self.backend.info.name,
        )

    def build_file(
        self, source: str | Path, output: str | Path | None = None
    ) -> BuildResult:
        source_path = Path(source)
        if output is None:
            output = source_path.with_suffix(".exe")
        try:
            raw = source_path.read_bytes()
        except OSError as exc:
            raise error("XV0001", f"无法读取 X 源文件：{exc}", SourceSpan(str(source_path), 1, 1)) from exc
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise error(
                "XV0002", f"X 源文件必须是 UTF-8：{exc}", SourceSpan(str(source_path), 1, 1)
            ) from exc
        return self.build_text(text, str(source_path), output)


def compile_text(text: str, source: str = "<memory>") -> IRModule:
    """Convenience: lexical/syntax/semantic/lowering only; never starts g++."""
    return Compiler().frontend(text, source)


def compile_file(source: str | Path) -> IRModule:
    path = Path(source)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise error("XV0001", f"无法读取 X 源文件：{exc}", SourceSpan(str(path), 1, 1)) from exc
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise error("XV0002", f"X 源文件必须是 UTF-8：{exc}", SourceSpan(str(path), 1, 1)) from exc
    return compile_text(text, str(path))


def diagnostic_from_exception(exc: Exception) -> Diagnostic | None:
    if isinstance(exc, DiagnosticError):
        return exc.diagnostic
    return None
