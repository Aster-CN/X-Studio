"""Versioned middle end for X v0.1.1 (grammar X-0.1.3).

The typed tree stays deliberately small and backend-facing.  X-0.1.3 adds
nominal numeric types and explicit conversion nodes; it keeps the wire format
``xcf-ir/0.2`` and language version ``0.1.1`` for Beta compatibility.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
from typing import TypeAlias

IR_FORMAT = "xcf-ir/0.2"
## X-0.1.3 (Aster correction, 2026-12-20): symmetrical closed limits.
## ASTER 2**32 applies to ordinary numeric types; loint alone gets 2**64.
INT_MIN = -(2**32)
INT_MAX = 2**32
LOINT_MIN = -(2**64)
LOINT_MAX = 2**64
FLOAT_LIMIT = float(2**32)


class XType(str, Enum):
    INT = "int"
    LOINT = "loint"
    FLOAT = "float"
    FLOATS = "floats"
    DOUBLE = "double"
    STR = "str"
    BOOL = "bool"
    LIST = "list"
    ANY = "any"
    UNIT = "unit"


NUMERIC_TYPES = frozenset({XType.INT, XType.LOINT, XType.FLOAT, XType.FLOATS, XType.DOUBLE})
INTEGER_TYPES = frozenset({XType.INT, XType.LOINT})
FLOAT_TYPES = frozenset({XType.FLOAT, XType.FLOATS, XType.DOUBLE})
VALUE_TYPES = NUMERIC_TYPES | {XType.STR, XType.LIST}
PRINTABLE_TYPES = VALUE_TYPES | {XType.ANY}


class IRExpr:
    ty: XType

    def to_obj(self) -> dict[str, object]:
        raise NotImplementedError


@dataclass(frozen=True)
class IRIntConst(IRExpr):
    value: int
    ty: XType = XType.INT

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.int", "type": self.ty.value, "value": self.value}


@dataclass(frozen=True)
class IRFloatConst(IRExpr):
    value: float
    ty: XType = XType.FLOAT

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.float", "type": self.ty.value, "value": self.value}


@dataclass(frozen=True)
class IRStrConst(IRExpr):
    value: str
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.str", "type": "str", "value": self.value}


@dataclass(frozen=True)
class IRBoolConst(IRExpr):
    """Boolean value plus source spelling (used only for direct display)."""

    value: bool
    spelling: str
    ty: XType = field(default=XType.BOOL, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.bool_const", "type": "bool",
                "value": self.value, "spelling": self.spelling}


@dataclass(frozen=True)
class IRVar(IRExpr):
    name: str
    ty: XType

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.var", "type": self.ty.value, "name": self.name}


@dataclass(frozen=True)
class IRUnaryNeg(IRExpr):
    operand: IRExpr
    ty: XType = XType.INT

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.neg", "type": self.ty.value, "operand": self.operand.to_obj()}


@dataclass(frozen=True)
class IRUnaryNot(IRExpr):
    operand: IRExpr
    ty: XType = field(default=XType.BOOL, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.not", "type": "bool", "operand": self.operand.to_obj()}


@dataclass(frozen=True)
class IRLogical(IRExpr):
    """Boolean operation with left-to-right short-circuit semantics."""

    op: str
    left: IRExpr
    right: IRExpr
    ty: XType = field(default=XType.BOOL, init=False)

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.logical", "type": "bool", "op": self.op,
            "left": self.left.to_obj(), "right": self.right.to_obj(),
        }


@dataclass(frozen=True)
class IRBinary(IRExpr):
    op: str
    left: IRExpr
    right: IRExpr
    ty: XType

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.binary", "type": self.ty.value, "op": self.op,
            "left": self.left.to_obj(), "right": self.right.to_obj(),
        }


@dataclass(frozen=True)
class IRCall(IRExpr):
    name: str
    args: tuple[IRExpr, ...]
    ty: XType = XType.INT
    symbol: str | None = None

    def to_obj(self) -> dict[str, object]:
        result: dict[str, object] = {
            "kind": "ir.call", "type": self.ty.value, "name": self.name,
            "args": [arg.to_obj() for arg in self.args],
        }
        if self.symbol is not None:
            result["symbol"] = self.symbol
        return result


@dataclass(frozen=True)
class IRConvert(IRExpr):
    value: IRExpr
    ty: XType

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.convert", "type": self.ty.value,
            "from_type": self.value.ty.value, "value": self.value.to_obj(),
        }


@dataclass(frozen=True)
class IRIntToStr(IRExpr):
    """Historical integer-to-string node, now also valid for ``loint``."""

    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.int_to_str", "type": "str", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRNumberToStr(IRExpr):
    """Exact two-decimal formatting for the floating X types."""

    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.number_to_str", "type": "str", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRBoolToStr(IRExpr):
    """Quoted boolean text: literal case retained, computed is True/False."""

    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.bool_to_str", "type": "str", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRStrQuote(IRExpr):
    """Visible double-quoted, escape-normalized view of a str (§85)."""

    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.str_quote", "type": "str", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRStrLen(IRExpr):
    """Unicode scalar-value count of a valid X ``str`` (X-0.1.5 §87)."""

    value: IRExpr
    ty: XType = field(default=XType.INT, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.str_len", "type": "int", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRListLiteral(IRExpr):
    """Ordered mixed-value list; allocation/display belong to the backend."""

    items: tuple[IRExpr, ...]
    ty: XType = field(default=XType.LIST, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.list_literal", "type": "list",
                "items": [item.to_obj() for item in self.items]}


@dataclass(frozen=True)
class IRListLen(IRExpr):
    value: IRExpr
    ty: XType = field(default=XType.INT, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.list_len", "type": "int", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRListIndex(IRExpr):
    """Dynamic element read returns an internal tagged value, not a surface type."""

    value: IRExpr
    index: IRExpr
    ty: XType = field(default=XType.ANY, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.list_index", "type": "any",
                "value": self.value.to_obj(), "index": self.index.to_obj()}


@dataclass(frozen=True)
class IRListToStr(IRExpr):
    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.list_to_str", "type": "str", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRAnyToStr(IRExpr):
    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.any_to_str", "type": "str", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRCompare(IRExpr):
    op: str
    left: IRExpr
    right: IRExpr
    ty: XType = field(default=XType.BOOL, init=False)

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.compare", "type": "bool", "op": self.op,
            "left": self.left.to_obj(), "right": self.right.to_obj(),
        }


class IRStmt:
    def to_obj(self) -> dict[str, object]:
        raise NotImplementedError


@dataclass(frozen=True)
class IRAssign(IRStmt):
    name: str
    expression: IRExpr
    ty: XType

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.assign", "type": self.ty.value, "name": self.name,
            "expression": self.expression.to_obj(),
        }


@dataclass(frozen=True)
class IRListAppend(IRStmt):
    target: IRExpr
    value: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.list_append", "target": self.target.to_obj(),
                "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRListSet(IRStmt):
    target: IRExpr
    index: IRExpr
    value: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.list_set", "target": self.target.to_obj(),
                "index": self.index.to_obj(), "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRPrint(IRStmt):
    value: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.print", "value": self.value.to_obj()}


@dataclass(frozen=True)
class IRLink(IRStmt):
    """Two confirmed printable operands emitted with a full-width comma."""

    left: IRExpr
    right: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.link", "spelling": "&/=&=",
            "operands": [self.left.to_obj(), self.right.to_obj()],
        }


@dataclass(frozen=True)
class IRShowMessage(IRStmt):
    title: IRExpr
    body: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.show_message",
            "title": self.title.to_obj(), "body": self.body.to_obj(),
        }


@dataclass(frozen=True)
class IRIf(IRStmt):
    branches: tuple[tuple[IRExpr, tuple["IRStmt", ...]], ...]
    else_body: tuple["IRStmt", ...]

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.if",
            "branches": [
                {"condition": c.to_obj(), "body": [s.to_obj() for s in b]}
                for c, b in self.branches
            ],
            "else": [s.to_obj() for s in self.else_body],
        }


@dataclass(frozen=True)
class IRWhile(IRStmt):
    condition: IRExpr
    body: tuple["IRStmt", ...]

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.while", "condition": self.condition.to_obj(),
            "body": [s.to_obj() for s in self.body],
        }


@dataclass(frozen=True)
class IRFor(IRStmt):
    """Bounded upward loop with an int bound evaluated once at entry."""

    name: str
    limit: IRExpr
    body: tuple["IRStmt", ...]

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.for", "variable": self.name,
            "limit": self.limit.to_obj(),
            "body": [s.to_obj() for s in self.body],
        }


@dataclass(frozen=True)
class IRBreak(IRStmt):
    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.break"}


@dataclass(frozen=True)
class IRContinue(IRStmt):
    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.continue"}


@dataclass(frozen=True)
class IRReturn(IRStmt):
    value: IRExpr | None

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.return", "value": None if self.value is None else self.value.to_obj()}


@dataclass(frozen=True)
class IRExprStmt(IRStmt):
    """Evaluate a call for its side effects; its type must be unit."""

    expression: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.expr_stmt", "expression": self.expression.to_obj()}


@dataclass(frozen=True)
class IRSumFunction:
    name: str
    parameter_types: tuple[str, ...]
    variadic: bool
    target: str
    expression: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.sum_function", "name": self.name,
            "parameter_types": list(self.parameter_types),
            "variadic": self.variadic, "target": self.target,
            "expression": self.expression.to_obj(),
        }


@dataclass(frozen=True)
class IRFunction:
    """A checked, value-returning ``dif`` function with a statement body."""

    name: str
    parameter_types: tuple[XType, ...]
    parameter_names: tuple[str, ...]
    locals: tuple[tuple[str, XType], ...]
    body: tuple[IRStmt, ...]
    return_type: XType = XType.INT
    symbol: str | None = None

    def to_obj(self) -> dict[str, object]:
        result: dict[str, object] = {
            "kind": "ir.dif_function", "name": self.name,
            "return_type": self.return_type.value,
            "parameters": [
                {"name": name, "type": ty.value}
                for name, ty in zip(self.parameter_names, self.parameter_types)
            ],
            "locals": [{"name": n, "type": t.value} for n, t in self.locals],
            "body": [s.to_obj() for s in self.body],
        }
        if self.symbol is not None:
            result["symbol"] = self.symbol
        return result


@dataclass(frozen=True)
class IRModule:
    source: str
    symbols: tuple[tuple[str, XType], ...]
    functions: tuple[IRSumFunction | IRFunction, ...]
    statements: tuple[IRStmt, ...]
    format: str = IR_FORMAT
    language_version: str = "0.1.1"
    mode: str = "headed"

    @property
    def uses_gui(self) -> bool:
        def has_gui(stmt: IRStmt) -> bool:
            if isinstance(stmt, IRShowMessage):
                return True
            if isinstance(stmt, IRIf):
                return any(has_gui(s) for _, body in stmt.branches for s in body) or any(
                    has_gui(s) for s in stmt.else_body
                )
            if isinstance(stmt, IRWhile):
                return any(has_gui(s) for s in stmt.body)
            if isinstance(stmt, IRFor):
                return any(has_gui(s) for s in stmt.body)
            return False

        return any(has_gui(s) for s in self.statements)

    def to_obj(self) -> dict[str, object]:
        return {
            "format": self.format,
            "language_version": self.language_version,
            "mode": self.mode,
            "source": self.source,
            "symbols": [{"name": n, "type": t.value} for n, t in self.symbols],
            "functions": [f.to_obj() for f in self.functions],
            "statements": [s.to_obj() for s in self.statements],
            "uses_gui": self.uses_gui,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_obj(), ensure_ascii=False, indent=2) + "\n"


SumExpr: TypeAlias = IRIntConst | IRStrConst | IRVar | IRUnaryNeg | IRBinary | IRCall | IRIntToStr | IRStrLen
