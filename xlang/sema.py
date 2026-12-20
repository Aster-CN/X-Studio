"""Static rules for X v0.1.1: bounded int, str, lexical variables, no guessing."""
from __future__ import annotations

from dataclasses import dataclass

from xcf.diagnostics import SourceSpan, error

from .ast import (
    Assignment,
    BinaryOp,
    Call,
    Compare,
    Expr,
    IfStmt,
    IntLiteral,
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
    VarRef,
    WhileStmt,
)
from .ir import (
    INT_MAX,
    INT_MIN,
    IRAssign,
    IRBinary,
    IRCall,
    IRCompare,
    IRExpr,
    IRIf,
    IRIntConst,
    IRIntToStr,
    IRPrint,
    IRReturn,
    IRShowMessage,
    IRStmt,
    IRStrConst,
    IRSumFunction,
    IRFunction,
    IRUnaryNeg,
    IRVar,
    IRWhile,
    XType,
)
from .tokens import Token

# Words that already name a surface construct or prototype builtin.
_RESERVED = frozenset({
    "dif", "printif", "int", "if", "ifs", "elif", "else", "for", "while",
    "wlier", "ste", "str", "list", "scunif", "ifinput", "andifs", "loint",
    "fulaot", "fulaots", "falot", "float", "floats", "dabou", "afts",
    "ifos", "rootos", "rtos", "return", "ruturn", "rututn", "uibox",
})
_INT_BINARY = frozenset({"+", "-", "*", "/", "%"})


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
            return False
        return any(scan(s) for s in self.statements)


class SemanticAnalyzer:
    def __init__(self) -> None:
        self.scopes: list[dict[str, XType]] = [{}]
        self.symbol_order: list[tuple[str, XType]] = []
        self._symbol_names: set[str] = set()
        self.functions: list[IRSumFunction | IRFunction] = []
        self.function_map: dict[str, IRSumFunction | IRFunction] = {}
        self._returning = False

    def _fail(self, code: str, message: str, span: SourceSpan) -> None:
        raise error(code, message, span)

    def _int_literal(self, expr: IntLiteral) -> IRIntConst:
        if not INT_MIN <= expr.value <= INT_MAX:
            self._fail(
                "XV3101",
                f"int 字面量 {expr.value} 超出本版有界 int 范围 [{INT_MIN}, {INT_MAX}]；"
                "按定义应改用 loint，但 loint 尚未接入本编译器",
                expr.span,
            )
        return IRIntConst(expr.value)

    def _lookup(self, name: str) -> XType | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

    def _reserve_name(self, name: str, span: SourceSpan, what: str) -> None:
        if name in _RESERVED:
            self._fail("XV3102", f"{what}名 {name!r} 是保留词/内建名，不能占用", span)

    # ---- pure bounded-sum declarations -------------------------------------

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
            if callee is None:
                self._fail(
                    "XV3111", f"这里只能调用此前定义的旧求和函数；{expr.name!r} 尚不可用",
                    expr.span,
                )
            if not 2 <= len(expr.args) <= 16:
                self._fail(
                    "XV3112", "求和函数调用需要 2～16 个实参（含 a、b 的贡献）", expr.span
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
                "v0.1.1 只接线旧求和形 dif 名(int/int……)：需两个 int 参数再加省略号；"
                "其余已答类型/返回写法尚未实现",
                fn.span,
            )
        if fn.target != fn.name:
            self._fail(
                "XV3105", "旧求和 dif 的返回式须以同名目标开头，例如 sum=a+b", fn.span
            )
        # Legacy bounded-sum form: a+b+…… .  The rightmost ellipsis is the
        # variadic tail; the typed IR stores only the fixed prefix and marks
        # the rest fold structurally (variadic=True).
        if not (
            isinstance(fn.expression, BinaryOp)
            and fn.expression.op == "+"
            and isinstance(fn.expression.right, RestTail)
        ):
            self._fail(
                "XV3116",
                "旧求和 dif 的返回式须以“+……”结尾，例如 sum=a+b+……；本版尚不支持一般多行函数体",
                fn.span,
            )
        expression = self._sum_expr(fn.expression.left)
        result = IRSumFunction(fn.name, fn.parameter_types, True, fn.target, expression)
        self.function_map[fn.name] = result
        self.functions.append(result)
        return result

    def _value_function(self, fn: DifFunction) -> IRFunction:
        """Check an explicit-ruturn ``dif`` (first two parameters are a, b)."""
        self._reserve_name(fn.name, fn.span, "函数")
        if fn.name in self.function_map:
            self._fail("XV3103", f"函数 {fn.name!r} 重复定义", fn.span)
        if not 1 <= len(fn.parameter_types) <= 2:
            self._fail(
                "XV3104",
                "本版 ruturn 型 dif 支持 1～2 个固定参数；第 1/2 个参数分别写作 a、b",
                fn.span,
            )
        if any(t not in {"int", "str"} for t in fn.parameter_types):
            self._fail(
                "XV3104", "本版 ruturn 型 dif 的参数类型仅支持 int 或 str",
                fn.span,
            )
        param_types = tuple(XType(t) for t in fn.parameter_types)
        names = ("a", "b")[: len(param_types)]
        # Register a signature before the body so direct recursion resolves;
        # the real body replaces this placeholder before analysis returns.
        placeholder = IRFunction(fn.name, param_types, names, (), ())
        self.function_map[fn.name] = placeholder
        saved_scopes, saved_symbols, saved_names, saved_returning = (
            self.scopes, self.symbol_order, self._symbol_names, self._returning,
        )
        self.scopes = [{name: ty for name, ty in zip(names, param_types)}]
        self.symbol_order = []
        self._symbol_names = set(names)
        self._returning = True
        try:
            body = tuple(self._stmt(stmt) for stmt in fn.body)
            locals_ = tuple(self.symbol_order)
        finally:
            self.scopes, self.symbol_order, self._symbol_names, self._returning = (
                saved_scopes, saved_symbols, saved_names, saved_returning,
            )
        if not self._always_returns(body):
            self._fail(
                "XV3401",
                f"dif {fn.name} 的 ruturn 型函数体可能执行到末尾；每条路径都必须以 ruturn 返回值",
                fn.span,
            )
        result = IRFunction(fn.name, param_types, names, locals_, body)
        self.function_map[fn.name] = result
        self.functions.append(result)
        return result

    @classmethod
    def _always_returns(cls, body: tuple[IRStmt, ...]) -> bool:
        for stmt in body:
            if isinstance(stmt, IRReturn):
                return True
            if isinstance(stmt, IRIf) and stmt.else_body:
                if all(cls._always_returns(branch_body) for _, branch_body in stmt.branches) \
                        and cls._always_returns(stmt.else_body):
                    return True
        return False

    # ---- ordinary script expressions ---------------------------------------

    def _expr(self, expr: Expr) -> IRExpr:
        if isinstance(expr, IntLiteral):
            return self._int_literal(expr)
        if isinstance(expr, StrLiteral):
            return IRStrConst(expr.value)
        if isinstance(expr, VarRef):
            ty = self._lookup(expr.name)
            if ty is None:
                self._fail(
                    "XV3201", f"变量 {expr.name!r} 在首次赋值前被使用，或不在当前词法作用域",
                    expr.span,
                )
            return IRVar(expr.name, ty)
        if isinstance(expr, UnaryNeg):
            operand = self._expr(expr.operand)
            if operand.ty is not XType.INT:
                self._fail("XV3202", "一元负号只作用于 int 表达式", expr.span)
            return IRUnaryNeg(operand)
        if isinstance(expr, BinaryOp):
            left = self._expr(expr.left)
            right = self._expr(expr.right)
            if expr.op == "+":
                if left.ty is XType.INT and right.ty is XType.INT:
                    return IRBinary("+", left, right, XType.INT)
                if left.ty is XType.STR and right.ty is XType.STR:
                    return IRBinary("+", left, right, XType.STR)
                self._fail("XV3203", "+ 的两边须同为 int（有界算术）或同为 str（拼接）", expr.span)
            if expr.op in {"-", "*", "/", "%"}:
                if left.ty is not XType.INT or right.ty is not XType.INT:
                    self._fail("XV3204", f"{expr.op} 只作用于两个 int 表达式", expr.span)
                return IRBinary(expr.op, left, right, XType.INT)
            self._fail("XV3205", f"v0.1.1 尚不支持运算符 {expr.op}", expr.span)
        if isinstance(expr, Call):
            if expr.name == "str":
                if len(expr.args) != 1:
                    self._fail("XV3210", "str(...) 需要且只需要一个 int 参数", expr.span)
                arg = self._expr(expr.args[0])
                if arg.ty is not XType.INT:
                    self._fail("XV3211", "str(...) 的参数必须是 int；本版不接受字符串转字符串", expr.span)
                return IRIntToStr(arg)
            callee = self.function_map.get(expr.name)
            if callee is None:
                if expr.name in {"printif", "uibox"}:
                    self._fail(
                        "XV3212", f"{expr.name} 是语句而非可嵌入表达式，不能用它的返回值", expr.span
                    )
                self._fail(
                    "XV3213",
                    f"{expr.name}(...) 尚不可调用；本版表达式只支持 str(int) 与此前定义的旧求和函数",
                    expr.span,
                )
            if isinstance(callee, IRSumFunction):
                if not 2 <= len(expr.args) <= 16:
                    self._fail("XV3214", "求和函数调用需要 2～16 个 int 实参", expr.span)
                wanted = (XType.INT,) * len(expr.args)
            else:
                if len(expr.args) != len(callee.parameter_types):
                    self._fail(
                        "XV3214",
                        f"{expr.name}(...) 需要 {len(callee.parameter_types)} 个实参，实际 {len(expr.args)} 个",
                        expr.span,
                    )
                wanted = callee.parameter_types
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
            return IRCall(callee.name, tuple(args))
        if isinstance(expr, RestTail):
            self._fail("XV3216", "…… 只能在当前 dif 参数头和求和体内；不能放在一般表达式", expr.span)
        self._fail("XV3200", "未知表达式节点", expr.span)

    def _compare(self, compare: Compare) -> IRCompare:
        left = self._expr(compare.left)
        right = self._expr(compare.right)
        if left.ty is not right.ty:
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
        self.scopes.append({})
        try:
            return tuple(self._stmt(stmt) for stmt in statements)
        finally:
            self.scopes.pop()

    def _stmt(self, stmt: Stmt) -> IRStmt:
        if isinstance(stmt, Assignment):
            return self._assign(stmt.name, self._expr(stmt.expression), stmt.span)
        if isinstance(stmt, PrintStmt):
            if self._returning:
                self._fail(
                    "XV3403",
                    "ruturn 型 dif 当前是纯计算函数，不能在函数体内使用 printif；请把打印放在调用处",
                    stmt.span,
                )
            value = self._expr(stmt.value)
            if value.ty not in {XType.INT, XType.STR}:
                self._fail("XV3310", "printif 只输出 int 或 str", stmt.span)
            return IRPrint(value)
        if isinstance(stmt, UiStmt):
            if self._returning:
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
            ibody = self._block(stmt.body)
            return IRWhile(icond, ibody)
        if isinstance(stmt, ReturnStmt):
            if not self._returning:
                self._fail("XV3400", "ruturn 只能写在 dif 的函数体内", stmt.span)
            value = self._expr(stmt.value)
            if value.ty is not XType.INT:
                self._fail("XV3402", "本版 dif 的 ruturn 只返回值 int（不是 str）", stmt.span)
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
