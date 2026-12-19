"""Driver: one direction through lex → parse → analyze → lower → backend.

The driver owns orchestration and backend lookup only.  Stages remain callable
individually so tools and tests can inspect or replace a boundary without
spawning processes or emitting native code.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .ast import Program
from .diagnostics import DiagnosticError, Diagnostic, error
from .ir import IRModule
from .lexer import lex
from .lower import lower
from .parser import parse_text
from .sema import SemanticModel, analyze
from .tokens import LexedLine
from .backends.base import Backend
from .backends.cpp import CppBackend


@dataclass(frozen=True, slots=True)
class BuildResult:
    source: str
    output: Path
    backend: str
    module: IRModule


class Compiler:
    """A configured compiler instance with an injectable backend."""

    def __init__(self, backend: Backend | None = None) -> None:
        self.backend: Backend = backend if backend is not None else CppBackend()

    def tokens(self, text: str, source: str = "<memory>") -> tuple[LexedLine, ...]:
        return lex(text, source)

    def parse(self, text: str, source: str = "<memory>") -> Program:
        return parse_text(text, source)

    def check(self, program: Program) -> SemanticModel:
        return analyze(program)

    def lower(self, program: Program, model: SemanticModel) -> IRModule:
        return lower(program, model)

    def frontend(self, text: str, source: str = "<memory>") -> IRModule:
        """Run the independent X front end and return typed IR."""
        ast = self.parse(text, source)
        model = self.check(ast)
        return self.lower(ast, model)

    def emit(self, module: IRModule) -> str:
        self.backend.prepare(module)
        return self.backend.emit(module)

    def emit_text(self, text: str, source: str = "<memory>") -> str:
        return self.emit(self.frontend(text, source))

    def build_module(self, module: IRModule, output: str | Path) -> Path:
        self.backend.prepare(module)
        return self.backend.build(module, output)

    def build_text(self, text: str, output: str | Path, source: str = "<memory>") -> BuildResult:
        module = self.frontend(text, source)
        target = self.build_module(module, output)
        return BuildResult(source, target, self.backend.info.name, module)


def load_source(path: str | Path) -> tuple[str, str]:
    p = Path(path)
    try:
        raw = p.read_bytes()
    except OSError as exc:
        raise error("XCF0000", f"无法读取源文件：{exc}") from exc
    try:
        return raw.decode("utf-8-sig"), str(p)
    except UnicodeDecodeError as exc:
        raise error("XCF0003", "源文件不是合法 UTF-8") from exc


BACKEND_FACTORIES: dict[str, Callable[[], Backend]] = {
    "cpp": CppBackend,
}


def create_backend(name: str = "cpp") -> Backend:
    try:
        factory = BACKEND_FACTORIES[name]
    except KeyError as exc:
        raise error("XCF0100", f"未知后端 {name!r}；当前注册：{', '.join(sorted(BACKEND_FACTORIES))}") from exc
    return factory()


def build_file(source: str | Path, output: str | Path, *, backend: str = "cpp") -> BuildResult:
    text, source_name = load_source(source)
    compiler = Compiler(create_backend(backend))
    return compiler.build_text(text, output, source_name)


def compile_text(text: str, source: str = "<memory>", *, backend: Backend | None = None) -> IRModule:
    return Compiler(backend).frontend(text, source)


def compile_file(path: str | Path) -> IRModule:
    text, source = load_source(path)
    return compile_text(text, source)


__all__ = [
    "BuildResult", "Compiler", "BACKEND_FACTORIES", "create_backend",
    "build_file", "compile_text", "compile_file", "load_source",
]
