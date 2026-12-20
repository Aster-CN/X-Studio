"""Versioned middle end for X v0.1.1.

The typed tree below is deliberately small and backend-facing.  It is not the
old C++-template IR of XCF-0 and does not promise ABI stability.  Frontends
produce it; backends must be able to consume it without importing parser/AST
internals.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import json
from typing import TypeAlias

IR_FORMAT = "xcf-ir/0.2"
INT_MIN = -16
INT_MAX = 16


class XType(str, Enum):
    INT = "int"
    STR = "str"
    BOOL = "bool"


class IRExpr:
    ty: XType

    def to_obj(self) -> dict[str, object]:
        raise NotImplementedError


@dataclass(frozen=True)
class IRIntConst(IRExpr):
    value: int
    ty: XType = field(default=XType.INT, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.int", "type": "int", "value": self.value}


@dataclass(frozen=True)
class IRStrConst(IRExpr):
    value: str
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.str", "type": "str", "value": self.value}


@dataclass(frozen=True)
class IRVar(IRExpr):
    name: str
    ty: XType

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.var", "type": self.ty.value, "name": self.name}


@dataclass(frozen=True)
class IRUnaryNeg(IRExpr):
    operand: IRExpr
    ty: XType = field(default=XType.INT, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.neg", "type": "int", "operand": self.operand.to_obj()}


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
    ty: XType = field(default=XType.INT, init=False)

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.call", "type": "int", "name": self.name,
            "args": [arg.to_obj() for arg in self.args],
        }


@dataclass(frozen=True)
class IRIntToStr(IRExpr):
    value: IRExpr
    ty: XType = field(default=XType.STR, init=False)

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.int_to_str", "type": "str", "value": self.value.to_obj()}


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
class IRPrint(IRStmt):
    value: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.print", "value": self.value.to_obj()}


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
    branches: tuple[tuple[IRCompare, tuple["IRStmt", ...]], ...]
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
    condition: IRCompare
    body: tuple["IRStmt", ...]

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.while", "condition": self.condition.to_obj(),
            "body": [s.to_obj() for s in self.body],
        }


@dataclass(frozen=True)
class IRReturn(IRStmt):
    value: IRExpr

    def to_obj(self) -> dict[str, object]:
        return {"kind": "ir.return", "value": self.value.to_obj()}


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

    def to_obj(self) -> dict[str, object]:
        return {
            "kind": "ir.dif_function", "name": self.name,
            "return_type": "int",
            "parameters": [
                {"name": name, "type": ty.value}
                for name, ty in zip(self.parameter_names, self.parameter_types)
            ],
            "locals": [{"name": n, "type": t.value} for n, t in self.locals],
            "body": [s.to_obj() for s in self.body],
        }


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


SumExpr: TypeAlias = IRIntConst | IRStrConst | IRVar | IRUnaryNeg | IRBinary | IRCall | IRIntToStr
