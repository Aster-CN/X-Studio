"""Surface AST for the X v0.1.1 headed/headless scripts and dif functions."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

from xcf.diagnostics import SourceSpan


# ---- expressions ---------------------------------------------------------


@dataclass(frozen=True, slots=True)
class IntLiteral:
    value: int
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class FloatLiteral:
    value: float
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class StrLiteral:
    value: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class BoolLiteral:
    """``true``/``false`` in any ASCII letter case; spelling is retained."""

    value: bool
    spelling: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class VarRef:
    name: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class Call:
    name: str
    args: tuple["Expr", ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class UnaryNeg:
    operand: "Expr"
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class UnaryNot:
    """Logical negation (``!`` in headed mode, ``not`` in headless)."""

    operand: "Expr"
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class BinaryOp:
    op: str
    left: "Expr"
    right: "Expr"
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class LogicalOp:
    """Short-circuit boolean operation: ``&&`` or ``||`` (canonical form)."""

    op: str
    left: "Expr"
    right: "Expr"
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ListLiteral:
    """Minimal mixed-value list literal: ``[]`` or ``[a, b, ...]``."""

    items: tuple["Expr", ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class MemberAccess:
    """Restricted member syntax; ``expr.lst`` is the list alias marker."""

    target: "Expr"
    name: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class IndexAccess:
    target: "Expr"
    index: "Expr"
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class RestTail:
    span: SourceSpan


Expr: TypeAlias = (
    IntLiteral | FloatLiteral | StrLiteral | BoolLiteral | VarRef | Call | UnaryNeg | BinaryOp
    | LogicalOp | UnaryNot | ListLiteral | MemberAccess | IndexAccess | RestTail
)


@dataclass(frozen=True, slots=True)
class Compare:
    op: str
    left: Expr
    right: Expr
    span: SourceSpan


# ---- statements ----------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Assignment:
    name: str
    expression: Expr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class AppendStmt:
    """Minimal ``lst.append(value)`` statement."""

    target: Expr
    argument: Expr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class IndexAssignment:
    """Minimal ``lst[index] = value`` statement."""

    target: Expr
    index: Expr
    value: Expr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class PrintStmt:
    value: Expr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class LinkStmt:
    """Confirmed minimal ``1 & 2`` / ``1 =&= 2`` printable link.

    The first-hand definition confirms two spellings of one link operator
    with the two-example output ``1，2``.  It does not define a storable
    result, chaining, precedence or nesting, so this is deliberately a
    statement over two operands, not a general expression node.
    """

    left: Expr
    right: Expr
    spelling: str
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class UiStmt:
    title: Expr
    body: Expr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class IfStmt:
    branches: tuple[tuple[object, tuple["Stmt", ...]], ...]
    else_body: tuple["Stmt", ...]
    span: SourceSpan
    dialect: str = "ifs"


@dataclass(frozen=True, slots=True)
class WhileStmt:
    condition: object
    body: tuple["Stmt", ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ForStmt:
    """X-0.1.5 bounded upward loop: ``for i in 最大值:``.

    The bound is an int expression.  The loop variable is an int visible in
    the surrounding function/program scope; body assignments to it use the
    super-limit rule.  The first slice keeps only this first-hand shape.
    """

    name: str
    limit: Expr
    body: tuple["Stmt", ...]
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class BreakStmt:
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ContinueStmt:
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ReturnStmt:
    value: Expr | None
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class ExprStmt:
    """A call statement; only no-value functions may be used this way."""

    expression: Expr
    span: SourceSpan


Stmt: TypeAlias = (
    Assignment | AppendStmt | IndexAssignment | PrintStmt | LinkStmt | UiStmt | IfStmt | WhileStmt | ForStmt
    | BreakStmt | ContinueStmt | ReturnStmt | ExprStmt
)


# ---- declarations and program -------------------------------------------


@dataclass(frozen=True, slots=True)
class SumFunction:
    """Legacy X-confirmed sum shape: `dif f(int/int……): f=a+b+……`."""

    name: str
    parameter_types: tuple[str, ...]
    variadic: bool
    target: str
    expression: Expr
    span: SourceSpan


@dataclass(frozen=True, slots=True)
class DifFunction:
    """Value-returning X ``dif`` with an explicit ``ruturn`` body.

    The original type-only form (``int`` / ``int/str``) keeps its historical
    names ``a`` and ``b``.  Python-style named parameters and an optional
    return annotation are carried separately; the parser uses empty names to
    ask the checker for the legacy names.
    """

    name: str
    parameter_types: tuple[str, ...]
    body: tuple[Stmt, ...]
    span: SourceSpan
    parameter_names: tuple[str, ...] = ()
    return_type: str | None = None


@dataclass(frozen=True, slots=True)
class Program:
    functions: tuple[SumFunction | DifFunction, ...]
    statements: tuple[Stmt, ...]
    source: str
    mode: str = "headed"


def pretty(node: object) -> str:
    """Compact deterministic dump used by unit tests (not a serialization API)."""

    def expr_text(e: object) -> str:
        if isinstance(e, IntLiteral):
            return str(e.value)
        if isinstance(e, FloatLiteral):
            return repr(e.value)
        if isinstance(e, StrLiteral):
            return repr(e.value)
        if isinstance(e, VarRef):
            return e.name
        if isinstance(e, Call):
            return e.name + "(" + ",".join(expr_text(a) for a in e.args) + ")"
        if isinstance(e, UnaryNeg):
            return "(-" + expr_text(e.operand) + ")"
        if isinstance(e, UnaryNot):
            return "(!" + expr_text(e.operand) + ")"
        if isinstance(e, LogicalOp):
            return "(" + expr_text(e.left) + e.op + expr_text(e.right) + ")"
        if isinstance(e, Compare):
            return "(" + expr_text(e.left) + e.op + expr_text(e.right) + ")"
        if isinstance(e, BinaryOp):
            return "(" + expr_text(e.left) + e.op + expr_text(e.right) + ")"
        if isinstance(e, RestTail):
            return "……"
        return repr(e)

    def condition_text(c: object) -> str:
        if isinstance(c, Compare):
            return expr_text(c.left) + c.op + expr_text(c.right)
        return expr_text(c)

    def stmt_lines(s: Stmt, indent: int) -> list[str]:
        pad = " " * indent
        if isinstance(s, Assignment):
            return [f"{pad}{s.name}={expr_text(s.expression)}"]
        if isinstance(s, PrintStmt):
            return [f"{pad}printif({expr_text(s.value)})"]
        if isinstance(s, LinkStmt):
            return [f"{pad}{expr_text(s.left)} {s.spelling} {expr_text(s.right)}"]
        if isinstance(s, UiStmt):
            return [f"{pad}uibox({expr_text(s.title)}, {expr_text(s.body)})"]
        if isinstance(s, WhileStmt):
            lines = [f"{pad}while {condition_text(s.condition)}:"]
            for x in s.body:
                lines.extend(stmt_lines(x, indent + 4))
            return lines
        if isinstance(s, ForStmt):
            lines = [f"{pad}for {s.name} in {expr_text(s.limit)}:"]
            for x in s.body:
                lines.extend(stmt_lines(x, indent + 4))
            return lines
        if isinstance(s, BreakStmt):
            return [pad + "break"]
        if isinstance(s, ContinueStmt):
            return [pad + "continue"]
        if isinstance(s, IfStmt):
            lines: list[str] = []
            for cond, body in s.branches:
                # ``ifs`` chains continue with ``ifs``; only an ``if`` chain
                # uses ``elif``.  Pretty-printing must stay parseable X.
                word = s.dialect
                lines.append(f"{pad}{word} {condition_text(cond)}:")
                for x in body:
                    lines.extend(stmt_lines(x, indent + 4))
            if s.else_body:
                lines.append(f"{pad}else:")
                for x in s.else_body:
                    lines.extend(stmt_lines(x, indent + 4))
            return lines
        if isinstance(s, ReturnStmt):
            return [f"{pad}ruturn {expr_text(s.value)}"]
        return [pad + repr(s)]

    if isinstance(node, Program):
        lines = [f"Program source={node.source!r}"]
        for fn in node.functions:
            if isinstance(fn, DifFunction):
                params = "/".join(fn.parameter_types)
                lines.append(f"  dif {fn.name}({params}):")
                for st in fn.body:
                    lines.extend(stmt_lines(st, 4))
            else:
                params = "/".join(fn.parameter_types) + ("……" if fn.variadic else "")
                lines.append(f"  dif {fn.name}({params}): {fn.target}={expr_text(fn.expression)}")
        for st in node.statements:
            lines.extend(stmt_lines(st, 2))
        return "\n".join(lines)
    return repr(node)
