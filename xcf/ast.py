"""Surface AST for the first X framework slice.

These are syntax-only nodes: no resolved types, runtime checks or host-specific
information belong here.  Later language surfaces lower into this common core.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from .diagnostics import SourceSpan


# ---- expressions ---------------------------------------------------------


@dataclass(frozen=True, slots=True)
class IntLiteral:
    value: int
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FloatLiteral:
    """Reserved AST slot; the current XCF-0 analyzer deliberately rejects it."""

    text: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class NameRef:
    name: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class IntCall:
    name: str
    args: tuple["IntExpr", ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class CheckedAdd:
    left: "IntExpr"
    right: "IntExpr"
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class RestTail:
    """The `……` tail inside a left-to-right sum expression."""

    span: SourceSpan


IntExpr: TypeAlias = IntLiteral | FloatLiteral | NameRef | IntCall | CheckedAdd | RestTail


@dataclass(frozen=True, slots=True)
class StrLiteral:
    value: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class StrFromInt:
    value: IntExpr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class StrConcat:
    parts: tuple["StrExpr", ...]
    span: SourceSpan


StrExpr: TypeAlias = StrLiteral | StrFromInt | StrConcat
ValueExpr: TypeAlias = IntExpr | StrExpr


# ---- declarations and statements ----------------------------------------


@dataclass(frozen=True, slots=True)
class SumReturn:
    """Surface one-line form `name=a+b+……` (not yet a general assignment)."""

    target: str
    expression: IntExpr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FunctionDef:
    name: str
    parameter_types: tuple[str, ...]
    variadic: bool
    body: tuple[SumReturn, ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class PrintStmt:
    value: ValueExpr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class UiStmt:
    title: StrExpr
    body: StrExpr
    span: SourceSpan


Stmt: TypeAlias = PrintStmt | UiStmt


@dataclass(frozen=True, slots=True)
class Program:
    functions: tuple[FunctionDef, ...]
    statements: tuple[Stmt, ...]
    source: str


def pretty(node: object) -> str:
    """Small deterministic AST dump used by CLI/tests (kept intentionally plain)."""

    if isinstance(node, Program):
        lines = [f"Program source={node.source!r}"]
        for fn in node.functions:
            lines.extend(pretty(fn).splitlines())
        for stmt in node.statements:
            lines.extend(pretty(stmt).splitlines())
        return "\n".join(lines)

    def expr_text(e: object) -> str:
        if isinstance(e, IntLiteral):
            return str(e.value)
        if isinstance(e, FloatLiteral):
            return e.text
        if isinstance(e, NameRef):
            return e.name
        if isinstance(e, IntCall):
            return f"{e.name}(" + ",".join(expr_text(a) for a in e.args) + ")"
        if isinstance(e, CheckedAdd):
            return f"({expr_text(e.left)}+{expr_text(e.right)})"
        if isinstance(e, RestTail):
            return "……"
        if isinstance(e, StrLiteral):
            return repr(e.value)
        if isinstance(e, StrFromInt):
            return f"str({expr_text(e.value)})"
        if isinstance(e, StrConcat):
            return "(" + "+".join(expr_text(p) for p in e.parts) + ")"
        return repr(e)

    if isinstance(node, FunctionDef):
        params = "/".join(node.parameter_types) + ("……" if node.variadic else "")
        lines = [f"  dif {node.name}({params}):"]
        for st in node.body:
            lines.append(f"    {st.target}={expr_text(st.expression)}")
        return "\n".join(lines)
    if isinstance(node, PrintStmt):
        return f"  printif {expr_text(node.value)}"
    if isinstance(node, UiStmt):
        return f"  uibox {expr_text(node.title)}, {expr_text(node.body)}"
    return repr(node)
