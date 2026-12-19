"""Typed, host-neutral IR between the X front end and replaceable back ends.

XCF-0 is intentionally small: it models only the currently accepted slice,
but it makes the boundary explicit.  No C++, g++, Windows or Python runtime
names appear in these data classes; those belong to a backend.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TypeAlias

IR_FORMAT = "xcf-ir/0.1"
MIN_ARGS = 2
MAX_ARGS = 2**4


@dataclass(frozen=True, slots=True)
class ValueType:
    name: str
    int_min: int | None = None
    int_max: int | None = None

    @property
    def is_integer(self) -> bool:
        return self.int_min is not None and self.int_max is not None


INT = ValueType("int", -(2**4), 2**4)
STR = ValueType("str")


@dataclass(frozen=True, slots=True)
class IRParam:
    name: str
    type: ValueType


# ---- expressions ---------------------------------------------------------


@dataclass(frozen=True, slots=True)
class IRIntConst:
    value: int


@dataclass(frozen=True, slots=True)
class IRStrConst:
    value: str


@dataclass(frozen=True, slots=True)
class IRCall:
    name: str
    args: tuple["IRIntExpr", ...]
    result_type: ValueType = INT


@dataclass(frozen=True, slots=True)
class IRIntToStr:
    value: "IRIntExpr"


@dataclass(frozen=True, slots=True)
class IRStrConcat:
    parts: tuple["IRStrExpr", ...]


@dataclass(frozen=True, slots=True)
class IRCheckedAdd:
    """One bounded signed addition step in a left-to-right sum fold."""

    type: ValueType = INT


IRIntExpr: TypeAlias = IRIntConst | IRCall
IRStrExpr: TypeAlias = IRStrConst | IRIntToStr | IRStrConcat
IRValueExpr: TypeAlias = IRIntExpr | IRStrExpr


# ---- declarations and program --------------------------------------------


@dataclass(frozen=True, slots=True)
class IRCheckedFold:
    """v0.1 body: add fixed parameters left-to-right, then every rest element.

    Later slices may add a general instruction/block IR.  Expanding this into
    a CFG now would invent semantics not yet approved; keeping the operation
    explicit still lets independent back ends share one analyzer result.
    """

    fixed_operands: tuple[str, ...]
    variadic_tail: str | None
    int_type: ValueType = INT


@dataclass(frozen=True, slots=True)
class IRFunction:
    name: str
    fixed_params: tuple[IRParam, ...]
    rest_param: IRParam | None
    result_type: ValueType
    body: IRCheckedFold


@dataclass(frozen=True, slots=True)
class IRPrint:
    value: IRValueExpr
    feature: str


@dataclass(frozen=True, slots=True)
class IRShowMessage:
    title: IRStrExpr
    body: IRStrExpr
    feature: str


IRStmt: TypeAlias = IRPrint | IRShowMessage


@dataclass(frozen=True, slots=True)
class IRModule:
    source_name: str
    functions: tuple[IRFunction, ...]
    statements: tuple[IRStmt, ...]
    features: frozenset[str]

    @property
    def needs_native_gui(self) -> bool:
        return any(isinstance(s, IRShowMessage) for s in self.statements)

    def to_obj(self) -> dict[str, object]:
        return {
            "format": IR_FORMAT,
            "source": self.source_name,
            "features": sorted(self.features),
            "functions": [
                {
                    "name": fn.name,
                    "fixed_params": [p.name for p in fn.fixed_params],
                    "fixed_types": [p.type.name for p in fn.fixed_params],
                    "rest_param": None if fn.rest_param is None else fn.rest_param.type.name,
                    "result_type": fn.result_type.name,
                    "body": {
                        "op": "checked_add_fold",
                        "operands": list(fn.body.fixed_operands),
                        "tail": fn.body.variadic_tail,
                        "int_domain": [fn.body.int_type.int_min, fn.body.int_type.int_max],
                    },
                }
                for fn in self.functions
            ],
            "statements": [_stmt_obj(s) for s in self.statements],
        }


def _value_obj(expr: IRValueExpr) -> dict[str, object]:
    if isinstance(expr, IRIntConst):
        return {"op": "int.const", "value": expr.value, "type": "int"}
    if isinstance(expr, IRStrConst):
        return {"op": "str.const", "value": expr.value, "type": "str"}
    if isinstance(expr, IRCall):
        return {"op": "call", "name": expr.name, "args": [_value_obj(a) for a in expr.args], "type": "int"}
    if isinstance(expr, IRIntToStr):
        return {"op": "int_to_str", "value": _value_obj(expr.value), "type": "str"}
    if isinstance(expr, IRStrConcat):
        return {"op": "str.concat", "parts": [_value_obj(p) for p in expr.parts], "type": "str"}
    raise TypeError(expr)


def _stmt_obj(stmt: IRStmt) -> dict[str, object]:
    if isinstance(stmt, IRPrint):
        return {"op": "printif", "feature": stmt.feature, "value": _value_obj(stmt.value)}
    return {
        "op": "uibox",
        "feature": stmt.feature,
        "title": _value_obj(stmt.title),
        "body": _value_obj(stmt.body),
    }
