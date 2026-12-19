"""Lower checked surface AST into typed, host-neutral IR."""
from __future__ import annotations

from .ast import (
    FunctionDef,
    IntCall,
    IntExpr,
    IntLiteral,
    PrintStmt,
    Program,
    StrConcat,
    StrExpr,
    StrFromInt,
    StrLiteral,
    UiStmt,
)
from .ir import (
    INT,
    STR,
    IRCall,
    IRCheckedFold,
    IRFunction,
    IRIntConst,
    IRIntToStr,
    IRModule,
    IRParam,
    IRPrint,
    IRShowMessage,
    IRStmt,
    IRStrConcat,
    IRStrConst,
    IRValueExpr,
)
from .sema import SemanticModel

FEATURE_HEADED = "xcf.surface.headed"
FEATURE_BOUNDED_INT = "xcf.semantics.bounded_int"
FEATURE_STR = "xcf.semantics.str"
FEATURE_PRINTIF = "xcf.builtin.printif"
FEATURE_UIBOX = "xcf.prototype.uibox"


def _lower_int(expr: IntExpr) -> IRIntConst | IRCall:
    if isinstance(expr, IntLiteral):
        return IRIntConst(expr.value)
    if isinstance(expr, IntCall):
        return IRCall(expr.name, tuple(_lower_int(a) for a in expr.args))
    raise AssertionError(f"non-int AST reached int lowering: {expr!r}")


def _lower_str(expr: StrExpr) -> IRStrConst | IRIntToStr | IRStrConcat:
    if isinstance(expr, StrLiteral):
        return IRStrConst(expr.value)
    if isinstance(expr, StrFromInt):
        return IRIntToStr(_lower_int(expr.value))
    if isinstance(expr, StrConcat):
        return IRStrConcat(tuple(_lower_str(part) for part in expr.parts))
    raise AssertionError(f"non-str AST reached string lowering: {expr!r}")


def _lower_function(fn: FunctionDef) -> IRFunction:
    return IRFunction(
        name=fn.name,
        fixed_params=(IRParam("a", INT), IRParam("b", INT)),
        rest_param=IRParam("……", INT) if fn.variadic else None,
        result_type=INT,
        body=IRCheckedFold(("a", "b"), "……" if fn.variadic else None, INT),
    )


def lower(program: Program, model: SemanticModel) -> IRModule:
    functions = tuple(_lower_function(fn) for fn in program.functions)
    statements: list[IRStmt] = []
    features: set[str] = {FEATURE_HEADED}
    if functions:
        features.add(FEATURE_BOUNDED_INT)
    if model.uses_string:
        features.add(FEATURE_STR)
    for stmt in program.statements:
        if isinstance(stmt, PrintStmt):
            value: IRValueExpr
            if isinstance(stmt.value, (IntLiteral, IntCall)):
                value = _lower_int(stmt.value)
                features.add(FEATURE_BOUNDED_INT)
            elif isinstance(stmt.value, (StrLiteral, StrFromInt, StrConcat)):
                value = _lower_str(stmt.value)
                features.add(FEATURE_STR)
                if isinstance(stmt.value, StrFromInt):
                    features.add(FEATURE_BOUNDED_INT)
            else:
                raise AssertionError(f"unclassified printif AST: {stmt.value!r}")
            statements.append(IRPrint(value, FEATURE_PRINTIF))
            features.add(FEATURE_PRINTIF)
        elif isinstance(stmt, UiStmt):
            statements.append(
                IRShowMessage(_lower_str(stmt.title), _lower_str(stmt.body), FEATURE_UIBOX)
            )
            features.add(FEATURE_UIBOX)
        else:
            raise AssertionError(stmt)
    return IRModule(program.source, functions, tuple(statements), frozenset(features))
