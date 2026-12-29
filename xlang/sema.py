"""Static rules for X v0.1.1, grammar X-0.1.3.

X-0.1.3 adds five nominal numeric types, numeric conversion/stringification,
named general ``dif`` parameters and optional return annotations.  It still
performs all semantic checks in this owned front end: no C++ rule decides X.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from xcf.diagnostics import SourceSpan, error

from .ast import (
    AppendStmt,
    Assignment,
    BinaryOp,
    BoolLiteral,
    BreakStmt,
    Call,
    Compare,
    ContinueStmt,
    Expr,
    FloatLiteral,
    ForStmt,
    IfStmt,
    IntLiteral,
    IndexAccess,
    IndexAssignment,
    ListLiteral,
    LinkStmt,
    LogicalOp,
    MemberAccess,
    PrintStmt,
    Program,
    RestTail,
    ReturnStmt,
    DifFunction,
    StrLiteral,
    Stmt,
    SumFunction,
    UiStmt,
    UnaryNeg,
    UnaryNot,
    VarRef,
    WhileStmt,
)
from .ir import (
    FLOAT_LIMIT,
    FLOAT_TYPES,
    INT_MAX,
    INT_MIN,
    INTEGER_TYPES,
    LOINT_MAX,
    LOINT_MIN,
    NUMERIC_TYPES,
    VALUE_TYPES,
    PRINTABLE_TYPES,
    IRAssign,
    IRBinary,
    IRBoolConst,
    IRBoolToStr,
    IRBreak,
    IRCall,
    IRCompare,
    IRContinue,
    IRConvert,
    IRExpr,
    IRFloatConst,
    IRFor,
    IRIf,
    IRIntConst,
    IRIntToStr,
    IRLogical,
    IRListAppend,
    IRListIndex,
    IRListLen,
    IRListLiteral,
    IRListSet,
    IRListToStr,
    IRAnyToStr,
    IRNumberToStr,
    IRPrint,
    IRLink,
    IRReturn,
    IRShowMessage,
    IRStmt,
    IRStrConst,
    IRStrLen,
    IRStrQuote,
    IRSumFunction,
    IRFunction,
    IRUnaryNeg,
    IRUnaryNot,
    IRVar,
    IRWhile,
    XType,
)

_RESERVED = frozenset({
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "break", "continue",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "falot", "float", "floats", "dabou", "afts",
    "ifos", "rootos", "rtos", "return", "ruturn", "rututn", "uibox", "len",
    "and", "or", "not",
})
_CONVERTERS = {
    "int": XType.INT,
    "loint": XType.LOINT,
    "float": XType.FLOAT,
    "floats": XType.FLOATS,
    "dabou": XType.DABOU,
}
_TYPE_BY_NAME = {ty.value: ty for ty in VALUE_TYPES}
_NUMERIC_ARITH = {"+", "-", "*", "/", "%"}
_BOOL_LITERAL_NAMES = frozenset({"true", "false"})


@dataclass(frozen=True)
class SemanticModel:
    symbols: tuple[tuple[str, XType], ...]
    functions: tuple[IRSumFunction | IRFunction, ...]
    statements: tuple[IRStmt, ...]

    @property
    def uses_gui(self) -> bool:
        def scan(stmt: IRStmt) -> bool:
            if isinstance(stmt, IRShowMessage):
                return True
            if isinstance(stmt, IRIf):
                return any(scan(s) for _, b in stmt.branches for s in b) or any(
                    scan(s) for s in stmt.else_body
                )
            if isinstance(stmt, IRWhile):
                return any(scan(s) for s in stmt.body)
            if isinstance(stmt, IRFor):
                return any(scan(s) for s in stmt.body)
            return False
        return any(scan(s) for s in self.statements)

    @property
    def uses_print(self) -> bool:
        def scan(stmt: IRStmt) -> bool:
            if isinstance(stmt, IRPrint):
                return True
            if isinstance(stmt, IRIf):
                return any(scan(s) for _, b in stmt.branches for s in b) or any(
                    scan(s) for s in stmt.else_body
                )
            if isinstance(stmt, IRWhile):
                return any(scan(s) for s in stmt.body)
            if isinstance(stmt, IRFor):
                return any(scan(s) for s in stmt.body)
            return False
        return any(scan(s) for s in self.statements)


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.scopes: list[dict[str, XType]] = [{}]
        self.symbol_order: list[tuple[str, XType]] = []
        self._symbol_names: set[str] = set()
        self.functions: list[IRSumFunction | IRFunction] = []
        self.function_map: dict[str, IRSumFunction | IRFunction] = {}
        self.function_lines: dict[str, int] = {}
        self._returning: XType | None = None
        self._loop_depth = 0

    def _fail(self, code: str, message: str, span: SourceSpan) -> None:
        raise error(code, message, span)

    def _int_literal(self, expr: IntLiteral) -> IRIntConst:
        if not INT_MIN <= expr.value <= INT_MAX:
            self._fail(
                "XV3101",
                f"int 字面量 {expr.value} 超出本版有界 int 范围 [{INT_MIN}, {INT_MAX}]；"
                "按定义应改用 loint(...)，或显式转换到所需类型",
                expr.span,
            )
        return IRIntConst(expr.value)

    def _float_literal(self, expr: FloatLiteral) -> IRFloatConst:
        if not math.isfinite(expr.value) or abs(expr.value) > FLOAT_LIMIT:
            self._fail(
                "XV3106",
                f"float 字面量 {expr.value} 超出本语法代浮点范围 "
                f"[{INT_MIN}, {INT_MAX}]；"
                "本版 float/floats/dabou 共用上下限 2**32，但保留各自精度",
                expr.span,
            )
        return IRFloatConst(expr.value, XType.FLOAT)

    def _lookup(self, name: str) -> XType | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def _reserve_name(self, name: str, span: SourceSpan, what: str) -> None:
        if name in _RESERVED or name.lower() in _BOOL_LITERAL_NAMES:
            self._fail("XV3102", f"{what}名 {name!r} 是保留词/内建名，不能占用", span)

    # ---- legacy bounded-sum declarations -----------------------------------

    def _sum_expr(self, expr: Expr) -> IRExpr:
        if isinstance(expr, IntLiteral):
            return self._int_literal(expr)
        if isinstance(expr, VarRef):
            if expr.name not in {"a", "b"}:
                self._fail(
                    "XV3110", "当前 dif 求和体的表达式只能直接使用参数 a、b（或调用较早定义的求和体）",
                    expr.span,
                )
            return IRVar(expr.name, XType.INT)
        if isinstance(expr, Call):
            callee = self.function_map.get(expr.name)
            if not isinstance(callee, IRSumFunction):
                self._fail(
                    "XV3111", f"这里只能调用此前定义的旧求和函数；{expr.name!r} 尚不可用",
                    expr.span,
                )
            if len(expr.args) < 2:
                self._fail(
                    "XV3112", "求和函数调用至少需要 2 个实参（含 a、b 的贡献）", expr.span
                )
            return IRCall(callee.name, tuple(self._sum_expr(a) for a in expr.args))
        if isinstance(expr, BinaryOp):
            if expr.op != "+":
                self._fail(
                    "XV3113", "旧求和体只允许 +；其它运算请写成普通脚本表达式",
                    expr.span,
                )
            return IRBinary("+", self._sum_expr(expr.left), self._sum_expr(expr.right), XType.INT)
        if isinstance(expr, RestTail):
            self._fail("XV3114", "…… 只能作为 dif 参数列表尾部的省略号，不能出现在求和体", expr.span)
        self._fail("XV3115", "旧求和体只支持整数常量、a、b、+ 与较早求和函数调用", expr.span)

    def _function(self, fn: SumFunction | DifFunction) -> IRSumFunction | IRFunction:
        if isinstance(fn, DifFunction):
            return self._value_function(fn)
        self._reserve_name(fn.name, fn.span, "函数")
        if fn.name in self.function_map:
            self._fail("XV3103", f"函数 {fn.name!r} 重复定义", fn.span)
        if fn.parameter_types != ("int", "int") or not fn.variadic:
            self._fail(
                "XV3104",
                "旧求和形 dif 名(int/int……)：需两个 int 参数再加省略号；"
                "新式有返回值函数请使用普通多行 ruturn 函数体",
                fn.span,
            )
        if fn.target != fn.name:
            self._fail(
                "XV3105", "旧求和 dif 的返回式须以同名目标开头，例如 sum=a+b", fn.span
            )
        if not (
            isinstance(fn.expression, BinaryOp)
            and fn.expression.op == "+"
            and isinstance(fn.expression.right, RestTail)
        ):
            self._fail(
                "XV3116",
                "旧求和 dif 的返回式须以“+……”结尾，例如 sum=a+b+……",
                fn.span,
            )
        expression = self._sum_expr(fn.expression.left)
        result = IRSumFunction(fn.name, fn.parameter_types, True, fn.target, expression)
        self.function_map[fn.name] = result
        self.functions.append(result)
        return result

    def _value_function(self, fn: DifFunction) -> IRFunction:
        self._reserve_name(fn.name, fn.span, "函数")
        if fn.name in self.function_map:
            self._fail("XV3103", f"函数 {fn.name!r} 重复定义", fn.span)
        if len(fn.parameter_types) > 32:
            self._fail("XV3104", "dif 至多支持 32 个参数；请拆分函数", fn.span)
        if any(t not in _TYPE_BY_NAME for t in fn.parameter_types):
            self._fail(
                "XV3104", "dif 参数类型仅支持 int/loint/float/floats/dabou/str", fn.span
            )
        param_types = tuple(_TYPE_BY_NAME[t] for t in fn.parameter_types)
        if fn.parameter_names:
            names = fn.parameter_names
            if len(names) != len(param_types):
                self._fail("XV3104", "dif 参数名与参数类型数量不一致", fn.span)
        else:
            if not 1 <= len(param_types) <= 2:
                self._fail(
                    "XV3108",
                    "超过两个参数请用 Python 风命名参数 dif f(a: int, b: int, ...):；"
                    "旧式只写类型最多两参数并固定名 a、b",
                    fn.span,
                )
            names = ("a", "b")[:len(param_types)]
        if len(set(names)) != len(names):
            self._fail("XV3109", "dif 参数名不能重复", fn.span)
        for nm in names:
            self._reserve_name(nm, fn.span, "参数")
            if nm in self.function_map or nm == fn.name:
                self._fail(
                    "XV3301", f"参数名 {nm!r} 与函数名冲突", fn.span
                )
        if fn.return_type is None:
            return_type = XType.INT
        elif fn.return_type in _TYPE_BY_NAME and fn.return_type != XType.BOOL.value:
            return_type = _TYPE_BY_NAME[fn.return_type]
        else:
            self._fail("XV3104", "dif 返回类型仅支持数值类型或 str", fn.span)
        placeholder = IRFunction(
            fn.name, param_types, names, (), (), return_type=return_type
        )
        self.function_map[fn.name] = placeholder
        self.function_lines[fn.name] = fn.span.line
        saved_scopes, saved_symbols, saved_names, saved_returning, saved_loop_depth = (
            self.scopes, self.symbol_order, self._symbol_names, self._returning,
            self._loop_depth,
        )
        self.scopes = [{name: ty for name, ty in zip(names, param_types)}]
        self.symbol_order = []
        self._symbol_names = set(names)
        self._returning = return_type
        self._loop_depth = 0
        try:
            body = tuple(self._stmt(stmt) for stmt in fn.body)
            locals_ = tuple(self.symbol_order)
        finally:
            self.scopes, self.symbol_order, self._symbol_names, self._returning, self._loop_depth = (
                saved_scopes, saved_symbols, saved_names, saved_returning,
                saved_loop_depth,
            )
        if not self._always_returns(body):
            self._fail(
                "XV3401",
                f"dif {fn.name} 的 ruturn 型函数体可能执行到末尾；每条路径都必须以 ruturn 返回值",
                fn.span,
            )
        result = IRFunction(
            fn.name, param_types, names, locals_, body, return_type=return_type
        )
        self.function_map[fn.name] = result
        self.functions.append(result)
        return result

    @classmethod
    def _always_returns(cls, body: tuple[IRStmt, ...]) -> bool:
        def has_loop_break(statements: tuple[IRStmt, ...]) -> bool:
            """A break directly in this loop body defeats the while-true rule.

            Nested loops own their breaks; a break inside an if belongs to the
            enclosing loop and therefore still counts here.
            """
            for s in statements:
                if isinstance(s, IRBreak):
                    return True
                if isinstance(s, IRIf):
                    if any(has_loop_break(b) for _, b in s.branches) or has_loop_break(s.else_body):
                        return True
                if isinstance(s, (IRWhile, IRFor)):
                    continue
            return False

        for stmt in body:
            if isinstance(stmt, IRReturn):
                return True
            if isinstance(stmt, IRIf) and stmt.else_body:
                if all(cls._always_returns(branch_body) for _, branch_body in stmt.branches) \
                        and cls._always_returns(stmt.else_body):
                    return True
            if isinstance(stmt, IRWhile):
                # Only a syntactic tautology qualifies: the first condition
                # check is guaranteed true, so a body that always returns
                # cannot fall through to the loop exit.  This is a small
                # conservative rule, not a general constant-expression engine.
                c = stmt.condition
                if isinstance(c, IRCompare) and c.op in {"==", "<=", ">="} and c.left == c.right \
                        and cls._always_returns(stmt.body) \
                        and not has_loop_break(stmt.body):
                    return True
        return False

    # ---- ordinary script expressions ---------------------------------------

    def _expr(self, expr: Expr) -> IRExpr:
        if isinstance(expr, IntLiteral):
            return self._int_literal(expr)
        if isinstance(expr, FloatLiteral):
            return self._float_literal(expr)
        if isinstance(expr, StrLiteral):
            return IRStrConst(expr.value)
        if isinstance(expr, BoolLiteral):
            return IRBoolConst(expr.value, expr.spelling)
        if isinstance(expr, Compare):
            return self._compare(expr)
        if isinstance(expr, VarRef):
            if expr.name.lower() in _BOOL_LITERAL_NAMES:
                self._fail(
                    "XV3206",
                    f"布尔字面量 {expr.name!r} 拼写未获确认；本版只接受 true、True、false、False 四种拼写，不能把它当作变量",
                    expr.span,
                )
            ty = self._lookup(expr.name)
            if ty is None:
                self._fail(
                    "XV3201", f"变量 {expr.name!r} 在首次赋值前被使用，或不在当前词法作用域",
                    expr.span,
                )
            return IRVar(expr.name, ty)
        if isinstance(expr, ListLiteral):
            items: list[IRExpr] = []
            for item in expr.items:
                checked = self._expr(item)
                if checked.ty not in PRINTABLE_TYPES:
                    self._fail("XV3219", "list 元素限于当前值类型（数值、str、list）", item.span)
                if checked.ty is XType.LIST and not (
                    isinstance(item, MemberAccess) and item.name == "lst"
                ):
                    self._fail(
                        "XV3219",
                        "列表字面量内嵌套 list 时必须显式写 .lst（如 a.lst）；裸 list 不自动嵌套",
                        item.span,
                    )
                items.append(checked)
            return IRListLiteral(tuple(items))
        if isinstance(expr, MemberAccess):
            target = self._expr(expr.target)
            if expr.name != "lst" or target.ty is not XType.LIST:
                self._fail("XV3219", "最小 list 仅支持 .lst 别名；.append 只能作为独立语句", expr.span)
            return target
        if isinstance(expr, IndexAccess):
            target = self._expr(expr.target)
            index = self._expr(expr.index)
            if target.ty is not XType.LIST:
                self._fail("XV3219", "索引目标必须是 list", expr.span)
            if index.ty is not XType.INT:
                self._fail("XV3219", "list 索引必须是 int 表达式", expr.index.span)
            return IRListIndex(target, index)
        if isinstance(expr, UnaryNeg):
            operand = self._expr(expr.operand)
            if operand.ty not in NUMERIC_TYPES:
                self._fail("XV3202", "一元负号只作用于数值表达式", expr.span)
            return IRUnaryNeg(operand, operand.ty)
        if isinstance(expr, UnaryNot):
            operand = self._expr(expr.operand)
            if operand.ty is not XType.BOOL:
                self._fail("XV3207", "逻辑非 ! / not 只作用于 bool 表达式", expr.span)
            return IRUnaryNot(operand)
        if isinstance(expr, LogicalOp):
            left = self._expr(expr.left)
            right = self._expr(expr.right)
            if left.ty is not XType.BOOL or right.ty is not XType.BOOL:
                self._fail(
                    "XV3208",
                    f"逻辑运算 {expr.op} 的两边必须都是 bool 表达式",
                    expr.span,
                )
            return IRLogical(expr.op, left, right)
        if isinstance(expr, BinaryOp):
            left = self._expr(expr.left)
            right = self._expr(expr.right)
            if expr.op == "+":
                if left.ty is right.ty and left.ty in NUMERIC_TYPES:
                    return IRBinary("+", left, right, left.ty)
                if left.ty is XType.STR and right.ty is XType.STR:
                    return IRBinary("+", left, right, XType.STR)
                self._fail("XV3203", "+ 的两边须同为同一数值类型（有界算术）或同为 str（拼接）", expr.span)
            if expr.op in _NUMERIC_ARITH:
                if left.ty is not right.ty or left.ty not in NUMERIC_TYPES:
                    self._fail("XV3204", f"{expr.op} 只作用于两个同类型的数值表达式", expr.span)
                if expr.op == "%" and left.ty not in INTEGER_TYPES:
                    self._fail("XV3204", "% 只作用于 int 或 loint；浮点类型不取模", expr.span)
                return IRBinary(expr.op, left, right, left.ty)
            self._fail("XV3205", f"尚不支持运算符 {expr.op}", expr.span)
        if isinstance(expr, Call):
            if expr.name in {"json.valid", "json.stringify", "json.decode_string"}:
                if len(expr.args) != 1:
                    self._fail(
                        "XV3210", f"{expr.name}(...) 需要且只需要一个 str 参数", expr.span
                    )
                arg = self._expr(expr.args[0])
                if arg.ty is not XType.STR:
                    self._fail(
                        "XV3215",
                        f"{expr.name}(...) 的实参应为 str，实际为 {arg.ty.value}",
                        expr.args[0].span,
                    )
                return IRCall(
                    expr.name, (arg,),
                    XType.BOOL if expr.name == "json.valid" else XType.STR,
                )
            if expr.name in {"scunif", "ifinput"}:
                if expr.args:
                    self._fail(
                        "XV3210", f"{expr.name}(...) 不接受实参；它从标准输入读取一行并返回 str",
                        expr.span,
                    )
                # scunif() and ifinput() are two spellings of the same input
                # boundary (Aster definition §4.8).  The IR keeps the name so
                # the explicit cpp backend can also provide its host shim;
                # default native lowers this call to its own Win32 reader.
                return IRCall(expr.name, (), XType.STR)
            if expr.name == "str":
                if len(expr.args) != 1:
                    self._fail("XV3210", "str(...) 需要且只需要一个数值参数", expr.span)
                arg = self._expr(expr.args[0])
                if arg.ty in INTEGER_TYPES:
                    return IRIntToStr(arg)
                if arg.ty in FLOAT_TYPES:
                    return IRNumberToStr(arg)
                if arg.ty is XType.BOOL:
                    return IRBoolToStr(arg)
                if arg.ty is XType.STR:
                    return IRStrQuote(arg)
                if arg.ty is XType.LIST:
                    return IRListToStr(arg)
                if arg.ty is XType.ANY:
                    return IRAnyToStr(arg)
                self._fail("XV3211", "str(...) 的参数必须是数值、bool、str 或 list", expr.span)
            if expr.name == "len":
                if len(expr.args) != 1:
                    self._fail("XV3217", "len(...) 需要且只需要一个 str 参数", expr.span)
                arg = self._expr(expr.args[0])
                if arg.ty is XType.LIST:
                    return IRListLen(arg)
                if arg.ty is not XType.STR:
                    self._fail(
                        "XV3218",
                        "len(...) 支持 str（Unicode 码点数）和 list（元素数）；其它类型尚未实现",
                        expr.span,
                    )
                return IRStrLen(arg)
            if expr.name in _CONVERTERS:
                if len(expr.args) != 1:
                    self._fail("XV3210", f"{expr.name}(...) 需要且只需要一个数值参数", expr.span)
                target = _CONVERTERS[expr.name]
                raw = expr.args[0]
                # A conversion call is also the explicit way to introduce a
                # wider literal: int(200) is still rejected, but
                # loint(200) and float(12) denote the target type directly.
                sign = 1
                atom = raw
                if isinstance(raw, UnaryNeg):
                    sign, atom = -1, raw.operand
                if isinstance(atom, IntLiteral) and target in (XType.LOINT, XType.FLOAT, XType.FLOATS, XType.DABOU):
                    number = sign * atom.value
                    if target is XType.LOINT:
                        if not (LOINT_MIN <= number <= LOINT_MAX):
                            self._fail(
                                "XV3105",
                                f"loint 有界范围 [{LOINT_MIN}, {LOINT_MAX}] 溢出",
                                atom.span,
                            )
                        arg = IRIntConst(number, XType.LOINT)
                        return arg
                    if abs(number) > FLOAT_LIMIT:
                        self._fail(
                            "XV3106",
                            f"{expr.name} 有界范围 [{INT_MIN}, {INT_MAX}] 溢出",
                            atom.span,
                        )
                    arg = IRFloatConst(float(number), target)
                    return arg
                # Floating literals are parsed with the default ``float``
                # (binary32) type.  When they are written inside an explicit
                # target-type constructor, keep the literal at the requested
                # type instead of first narrowing it through binary32.  For
                # example ``dabou(1.065)`` must be a double literal rather
                # than the widened value of ``float`` 1.065.
                if isinstance(atom, FloatLiteral) and target in (XType.FLOAT, XType.FLOATS, XType.DABOU):
                    number = sign * atom.value
                    if not math.isfinite(number) or abs(number) > FLOAT_LIMIT:
                        self._fail(
                            "XV3106",
                            f"{expr.name} 有界范围 [{INT_MIN}, {INT_MAX}] 溢出",
                            atom.span,
                        )
                    arg = IRFloatConst(float(number), target)
                    return arg
                arg = self._expr(raw)
                if arg.ty not in NUMERIC_TYPES:
                    self._fail("XV3211", f"{expr.name}(...) 只接受数值参数，不接受 str 或其它类型", expr.span)
                if arg.ty is target:
                    return arg
                return IRConvert(arg, target)
            callee = self.function_map.get(expr.name)
            if callee is None:
                if expr.name in {"printif", "uibox"}:
                    self._fail(
                        "XV3212", f"{expr.name} 是语句而非可嵌入表达式，不能用它的返回值", expr.span
                    )
                self._fail(
                    "XV3213",
                    f"{expr.name}(...) 尚不可调用；支持数值转换/str(...) 与此前定义的函数",
                    expr.span,
                )
            if (
                self._returning is None
                and expr.span.line < self.function_lines.get(callee.name, 0)
            ):
                self._fail(
                    "XV3213",
                    f"{expr.name}(...) 尚不可调用；顶层语句只能调用此前定义的函数",
                    expr.span,
                )
            if isinstance(callee, IRSumFunction):
                if len(expr.args) < 2:
                    self._fail("XV3214", "求和函数调用至少需要 2 个 int 实参", expr.span)
                wanted = (XType.INT,) * len(expr.args)
                result_type = XType.INT
            else:
                if len(expr.args) != len(callee.parameter_types):
                    self._fail(
                        "XV3214",
                        f"{expr.name}(...) 需要 {len(callee.parameter_types)} 个实参，实际 {len(expr.args)} 个",
                        expr.span,
                    )
                wanted = callee.parameter_types
                result_type = callee.return_type
            args: list[IRExpr] = []
            for arg, expected in zip(expr.args, wanted):
                checked = self._expr(arg)
                if checked.ty is not expected:
                    self._fail(
                        "XV3215",
                        f"{expr.name}(...) 的实参应为 {expected.value}，实际为 {checked.ty.value}",
                        arg.span,
                    )
                args.append(checked)
            return IRCall(callee.name, tuple(args), result_type)
        if isinstance(expr, RestTail):
            self._fail("XV3216", "…… 只能在旧 dif 参数头和求和体内；不能放在一般表达式", expr.span)
        self._fail("XV3200", "未知表达式节点", expr.span)

    def _compare(self, compare: IRExpr | Compare | BoolLiteral | VarRef | LogicalOp | UnaryNot) -> IRExpr:
        if isinstance(compare, (LogicalOp, UnaryNot)):
            value = self._expr(compare)
            if value.ty is not XType.BOOL:
                self._fail("XV3224", "单独的 ifs/while 条件必须是 bool 值", compare.span)
            return value
        if isinstance(compare, BoolLiteral):
            return self._expr(compare)
        if isinstance(compare, VarRef):
            value = self._expr(compare)
            if value.ty is not XType.BOOL:
                self._fail("XV3224", "单独的 ifs/while 条件必须是 bool 值", compare.span)
            return value
        left = self._expr(compare.left)
        right = self._expr(compare.right)
        if left.ty in {XType.LIST, XType.ANY} or right.ty in {XType.LIST, XType.ANY}:
            self._fail("XV3223", "list 与动态元素值当前不参与比较", compare.span)
        numeric_pair = left.ty in NUMERIC_TYPES and right.ty in NUMERIC_TYPES
        if left.ty is not right.ty and not numeric_pair:
            self._fail(
                "XV3220", f"比较两边类型不同：{left.ty.value} 与 {right.ty.value}", compare.span
            )
        if left.ty is XType.BOOL:
            self._fail("XV3221", "比较结果不能继续作为比较操作数", compare.span)
        if left.ty is XType.STR and compare.op not in {"==", "!="}:
            self._fail("XV3222", "str 在本版只支持 == 和 !=；不支持字符串大小排序", compare.span)
        return IRCompare(compare.op, left, right)

    # ---- statements --------------------------------------------------------

    def _assign(self, name: str, expression: IRExpr, span: SourceSpan) -> IRAssign:
        self._reserve_name(name, span, "变量")
        if name in self.function_map:
            self._fail("XV3301", f"变量名 {name!r} 与此前定义的函数重名", span)
        existing = self._lookup(name)
        if existing is not None:
            if existing is not expression.ty:
                self._fail(
                    "XV3302",
                    f"变量 {name!r} 已是 {existing.value}，不能赋值为 {expression.ty.value}",
                    span,
                )
        else:
            self.scopes[-1][name] = expression.ty
            if name not in self._symbol_names:
                self._symbol_names.add(name)
                self.symbol_order.append((name, expression.ty))
        return IRAssign(name, expression, expression.ty)

    def _block(self, statements: tuple[Stmt, ...] | list[Stmt]) -> tuple[IRStmt, ...]:
        # Aster's first-hand definition (definition ledger §36, 2026-12-19):
        # ordinary variables use function/program scope; control blocks do
        # not introduce a separate variable scope.  The C++ emitter likewise
        # hoists each function's locals, so keeping one active scope here also
        # makes static types and generated storage agree for every branch.
        return tuple(self._stmt(stmt) for stmt in statements)

    def _stmt(self, stmt: Stmt) -> IRStmt:
        if isinstance(stmt, Assignment):
            return self._assign(stmt.name, self._expr(stmt.expression), stmt.span)
        if isinstance(stmt, AppendStmt):
            target = self._expr(stmt.target)
            argument = self._expr(stmt.argument)
            if target.ty is not XType.LIST:
                self._fail("XV3219", "append 的目标必须是 list", stmt.span)
            if argument.ty not in PRINTABLE_TYPES:
                self._fail("XV3219", "append 的参数必须是当前值类型", stmt.argument.span)
            return IRListAppend(target, argument)
        if isinstance(stmt, IndexAssignment):
            target = self._expr(stmt.target)
            index = self._expr(stmt.index)
            value = self._expr(stmt.value)
            if target.ty is not XType.LIST:
                self._fail("XV3219", "索引赋值的目标必须是 list", stmt.span)
            if index.ty is not XType.INT:
                self._fail("XV3219", "list 索引必须是 int 表达式", stmt.index.span)
            if value.ty not in PRINTABLE_TYPES:
                self._fail("XV3219", "索引赋值的值必须是当前值类型", stmt.value.span)
            return IRListSet(target, index, value)
        if isinstance(stmt, PrintStmt):
            if self._returning is not None:
                self._fail(
                    "XV3403",
                    "ruturn 型 dif 当前是纯计算函数，不能在函数体内使用 printif；请把打印放在调用处",
                    stmt.span,
                )
            value = self._expr(stmt.value)
            if value.ty not in PRINTABLE_TYPES and value.ty is not XType.BOOL:
                self._fail("XV3340", "printif 只输出数值、bool、str、list 或其动态元素", stmt.span)
            return IRPrint(value)
        if isinstance(stmt, LinkStmt):
            if self._returning is not None:
                self._fail(
                    "XV3403",
                    "ruturn 型 dif 当前是纯计算函数，不能在函数体内使用链接输出 &/=&=；请把链接放在调用处",
                    stmt.span,
                )
            left = self._expr(stmt.left)
            right = self._expr(stmt.right)
            for operand in (left, right):
                if operand.ty not in PRINTABLE_TYPES and operand.ty is not XType.BOOL:
                    self._fail(
                        "XV3240",
                        "链接 &/=&= 的操作数必须是可打印的数值、bool、str、list 或其动态元素",
                        stmt.span,
                    )
            return IRLink(left, right)
        if isinstance(stmt, UiStmt):
            if self._returning is not None:
                self._fail(
                    "XV3404",
                    "ruturn 型 dif 当前是纯计算函数，不能在函数体内使用 uibox",
                    stmt.span,
                )
            title = self._expr(stmt.title)
            body = self._expr(stmt.body)
            if title.ty is not XType.STR or body.ty is not XType.STR:
                self._fail("XV3311", "uibox(标题, 正文) 的两个参数都必须是 str", stmt.span)
            return IRShowMessage(title, body)
        if isinstance(stmt, IfStmt):
            branches: list[tuple[IRCompare, tuple[IRStmt, ...]]] = []
            for cond, body in stmt.branches:
                icond = self._compare(cond)
                ibody = self._block(body)
                branches.append((icond, ibody))
            else_body = self._block(stmt.else_body) if stmt.else_body else ()
            return IRIf(tuple(branches), else_body)
        if isinstance(stmt, WhileStmt):
            icond = self._compare(stmt.condition)
            self._loop_depth += 1
            try:
                ibody = self._block(stmt.body)
            finally:
                self._loop_depth -= 1
            return IRWhile(icond, ibody)
        if isinstance(stmt, ForStmt):
            limit = self._expr(stmt.limit)
            if limit.ty is not XType.INT:
                self._fail(
                    "XV3305",
                    "for 的循环最大值必须是 int 表达式；其它类型请先显式转换",
                    stmt.limit.span,
                )
            # The existing function/program-scope assignment rule deliberately
            # reuses an existing int i.  A str/other type is a type error.
            self._assign(stmt.name, IRIntConst(0), stmt.span)
            self._loop_depth += 1
            try:
                body = self._block(stmt.body)
            finally:
                self._loop_depth -= 1
            return IRFor(stmt.name, limit, body)
        if isinstance(stmt, BreakStmt):
            if self._loop_depth == 0:
                self._fail("XV3303", "break 只能直接写在 while 或 for 循环体内", stmt.span)
            return IRBreak()
        if isinstance(stmt, ContinueStmt):
            if self._loop_depth == 0:
                self._fail("XV3304", "continue 只能直接写在 while 或 for 循环体内", stmt.span)
            return IRContinue()
        if isinstance(stmt, ReturnStmt):
            if self._returning is None:
                self._fail("XV3400", "ruturn 只能写在 dif 的函数体内", stmt.span)
            value = self._expr(stmt.value)
            expected = self._returning
            if value.ty is not expected:
                if expected is XType.INT:
                    self._fail(
                        "XV3402", f"ruturn 期望 int，实际为 {value.ty.value}；需要其它返回型请加 -> type 注记",
                        stmt.span,
                    )
                self._fail(
                    "XV3402", f"ruturn 期望 {expected.value}，实际为 {value.ty.value}", stmt.span
                )
            return IRReturn(value)
        self._fail("XV3300", "未知语句节点", stmt.span)

    def analyze(self, program: Program) -> SemanticModel:
        for fn in program.functions:
            self._function(fn)
        statements = tuple(self._stmt(stmt) for stmt in program.statements)
        model = SemanticModel(tuple(self.symbol_order), tuple(self.functions), statements)
        if model.uses_gui and model.uses_print:
            self._fail(
                "XV3320",
                "uibox 窗口程序与 printif 控制台输出在本版暂不能混用；请选一种入口",
                program.statements[0].span if program.statements else SourceSpan(program.source, 1, 1),
            )
        return model


def analyze(program: Program) -> SemanticModel:
    return SemanticAnalyzer().analyze(program)
