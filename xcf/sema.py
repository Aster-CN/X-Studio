"""Name resolution and static semantics for the first XCF slice."""
from __future__ import annotations

from dataclasses import dataclass

from .ast import (
    CheckedAdd,
    FunctionDef,
    IntCall,
    IntExpr,
    IntLiteral,
    NameRef,
    PrintStmt,
    Program,
    RestTail,
    StrConcat,
    StrExpr,
    StrFromInt,
    StrLiteral,
    UiStmt,
)
from .diagnostics import DiagnosticError, error
from .ir import INT, MAX_ARGS, MIN_ARGS

# Names from X's current reserved surface.  This table is the *only* place the
# analyzer needs it; host-language keyword lists are deliberately not consulted.
KEYWORDS = frozenset({
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "falot", "float", "floats", "dabou", "afts",
    "ifos", "rootos", "rtos", "return", "ruturn", "rututn", "uibox",
})
BUILTIN_STATEMENTS = frozenset({"printif", "uibox"})


@dataclass(frozen=True, slots=True)
class FunctionSig:
    name: str
    min_args: int
    max_args: int


@dataclass(frozen=True, slots=True)
class SemanticModel:
    functions: dict[str, FunctionSig]
    has_print: bool
    has_ui: bool
    uses_string: bool


def _int_operands(expr: IntExpr) -> tuple[list[str], bool]:
    """Inspect a parsed sum; return named operands and whether `……` is last."""

    flat: list[IntExpr] = []

    def visit(node: IntExpr) -> bool:
        if isinstance(node, CheckedAdd):
            return visit(node.left) and visit(node.right)
        flat.append(node)
        return True

    if not visit(expr):
        return [], False
    names: list[str] = []
    saw_tail = False
    for i, node in enumerate(flat):
        if isinstance(node, RestTail):
            if saw_tail or i != len(flat) - 1:
                return [], False
            saw_tail = True
        elif isinstance(node, NameRef):
            if saw_tail:
                return [], False
            names.append(node.name)
        else:
            return [], False
    return names, saw_tail


def _check_int(expr: IntExpr, functions: dict[str, FunctionSig]) -> None:
    if isinstance(expr, IntLiteral):
        if expr.value < INT.int_min or expr.value > INT.int_max:
            raise error(
                "XCF3010",
                f"整数字面量 {expr.value} 超出 X 的 int 范围 [{INT.int_min}, {INT.int_max}]；请改用 loint",
                expr.span,
            )
        return
    if isinstance(expr, IntCall):
        sig = functions.get(expr.name)
        if sig is None:
            raise error("XCF3001", f"调用未知函数 {expr.name}(...)", expr.span)
        count = len(expr.args)
        if count < sig.min_args or count > sig.max_args:
            raise error(
                "XCF3002",
                f"{expr.name} 需要 {sig.min_args} 至 {sig.max_args} 个 int 实参，实际 {count} 个",
                expr.span,
            )
        for arg in expr.args:
            _check_int(arg, functions)
        return
    raise error("XCF3013", "这里需要 int 字面量或已定义的 int 函数调用", expr.span)


def _check_str(expr: StrExpr, functions: dict[str, FunctionSig]) -> None:
    if isinstance(expr, StrLiteral):
        return
    if isinstance(expr, StrFromInt):
        _check_int(expr.value, functions)
        return
    if isinstance(expr, StrConcat):
        for part in expr.parts:
            _check_str(part, functions)
        return
    raise error("XCF3007", "这里需要 str；不做 int→str 隐式转换，请写 str(...)", expr.span)


def _validate_function(fn: FunctionDef) -> None:
    if len(fn.parameter_types) != 2 or any(t != "int" for t in fn.parameter_types) or not fn.variadic:
        raise error(
            "XCF3004",
            "XCF-0 只接线已确认的 dif 形状：（int/int……）；其他参数类型/返回/普通变参尚未支持",
            fn.span,
        )
    if len(fn.body) != 1:
        raise error("XCF3022", "XCF-0 每个 dif 只支持一行求和返回体", fn.span)
    stmt = fn.body[0]
    names, tail = _int_operands(stmt.expression)
    if stmt.target != fn.name or names != ["a", "b"] or not tail:
        raise error(
            "XCF3022",
            f"XCF-0 函数体须写成 {fn.name}=a+b+……（结果赋给函数名，前两参为 a、b）",
            stmt.span,
        )


def analyze(program: Program) -> SemanticModel:
    """Return the checked semantic model or raise one structured DiagnosticError."""

    functions: dict[str, FunctionSig] = {}
    for fn in program.functions:
        if fn.name in BUILTIN_STATEMENTS:
            raise error("XCF3003", f"{fn.name} 是内建入口，不能重定义", fn.span)
        if fn.name in KEYWORDS:
            raise error("XCF3004", f"{fn.name} 是保留名，不能用作函数名", fn.span)
        if fn.name in functions:
            raise error("XCF3005", f"函数 {fn.name} 定义了不止一次", fn.span)
        _validate_function(fn)
        functions[fn.name] = FunctionSig(fn.name, MIN_ARGS, MAX_ARGS)

    has_print = any(isinstance(s, PrintStmt) for s in program.statements)
    ui_stmt = next((s for s in program.statements if isinstance(s, UiStmt)), None)
    has_ui = ui_stmt is not None
    if has_print and has_ui:
        assert ui_stmt is not None
        raise error(
            "XCF3008",
            "XCF-0 不把 printif 与 uibox 混在同一程序：含 uibox 时生成 GUI 子系统，控制台 stdout 不保证可见",
            ui_stmt.span,
        )

    uses_string = False
    for stmt in program.statements:
        if isinstance(stmt, PrintStmt):
            value = stmt.value
            if isinstance(value, (IntLiteral, IntCall)):
                _check_int(value, functions)
            elif isinstance(value, (StrLiteral, StrFromInt, StrConcat)):
                uses_string = True
                _check_str(value, functions)
            else:
                raise error("XCF3007", "printif 当前只接受受检 int 或文本表达式", stmt.span)
        elif isinstance(stmt, UiStmt):
            uses_string = True
            _check_str(stmt.title, functions)
            _check_str(stmt.body, functions)
    return SemanticModel(functions, has_print, has_ui, uses_string)
