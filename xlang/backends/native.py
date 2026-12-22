"""Native x86-64 backend for the first X subset.

The compiler seed is Python, but a successful native build launches no C/C++
compiler and embeds no Python interpreter.  The backend consumes the typed
X IR and writes Win64 machine code plus a PE32+ executable.  The generated
program talks only to Windows kernel32/user32, with its own checked integer
arithmetic, strings, integer formatting and bump allocator in machine code.

First milestone scope: ``int``, ``str`` and comparison booleans; checked
arithmetic, branches, while, recursion, value-returning dif, the legacy
variadic checked-sum dif, and ``uibox`` through the Windows API.  Other
numeric types are rejected with a clear NativeUnsupported error for now,
never silently compiled by a host language.
"""
from __future__ import annotations

from pathlib import Path
import struct

from xcf.diagnostics import BackendError

from .base import Backend, BackendInfo
from .native_asm import (
    Asm, RAX, RCX, RDX, RBX, RSP, RBP, RSI, RDI, R8, R9, R10, R11, R12,
    R13, R14, R15, build_imports, finalize_imports, write_pe, align_up,
)
from ..ir import (
    INT_MIN, INT_MAX, IRModule, IRSumFunction, IRFunction, IRExpr, IRStmt,
    IRIntConst, IRFloatConst, IRStrConst, IRVar, IRUnaryNeg, IRBinary,
    IRCall, IRConvert, IRIntToStr, IRNumberToStr, IRCompare, IRAssign,
    IRPrint, IRShowMessage, IRIf, IRWhile, IRReturn, XType,
)
ROOT = Path(__file__).resolve().parents[2]


class NativeUnsupported(BackendError):
    """Raised when the native backend has no honest lowering for an IR node."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="XNAT9001")


ARENA_SIZE = 32 * 1024 * 1024
ARENA_POS = 0
ARENA_BUF = 16
ARENA_END = ARENA_BUF + ARENA_SIZE
WORD = 8
SCRATCH = 2048
REGS = ("rcx", "rdx", "r8", "r9")
ARG_REGS = (RCX, RDX, R8, R9)


class NativeBackend(Backend):
    info = BackendInfo(
        name="native-x64",
        artifact_kind="native PE32+ x86-64 executable (first X core subset)",
        borrowed=("Windows kernel32/user32 system APIs and PE loader (OS boundary; planned exit does not apply to the OS)",
                  "build-time seed interpreter Python and workbench Tk (still borrowed; not embedded in produced EXE)"),
        owned=("front-end", "static semantics", "typed IR lowering",
               "pure-Python x86-64 encoder", "PE64 writer", "native runtime helpers"),
    )

    def __init__(self) -> None:
        self.a: Asm | None = None
        self.rdata: bytearray | None = None
        self.rdata_labels: dict[str, int] = {}
        self.imports = None
        self.strings: dict[str, str] = {}
        self.globals: dict[str, int] = {}
        self.functions: dict[str, IRSumFunction | IRFunction] = {}
        self.current_locals: dict[str, int] | None = None
        self.current_function: IRSumFunction | IRFunction | None = None
        self.return_label: str | None = None
        self.frame_size = 0
        self.local_count = 0
        self.depth = 0
        self.counter = 0

    # -- public Backend contract --------------------------------------
    def emit(self, module: IRModule) -> str:
        code = self._script(module)
        return ("; X native-x64 machine-code image (x86-64)\n"
                + code.hex() + "\n")

    def build(self, module: IRModule, output: str | Path) -> Path:
        target = Path(output).resolve()
        try:
            target.relative_to(ROOT)
        except ValueError as exc:
            raise BackendError(f"输出必须留在 {ROOT} 内：{target}") from exc
        payload = self._script(module)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(payload)
        return target

    # -- small helpers ------------------------------------------------
    def _fresh(self, prefix: str) -> str:
        self.counter += 1
        return f"l.{prefix}.{self.counter}"

    def _add_string(self, label: str, value: str) -> None:
        if label in self.rdata_labels:
            return
        data = value.encode("utf-8")
        while len(self.rdata) % 8:  # type: ignore[union-attr]
            self.rdata.append(0)  # type: ignore[union-attr]
        self.rdata_labels[label] = len(self.rdata)  # type: ignore[arg-type]
        self.rdata.extend(struct.pack("<Q", len(data)))  # type: ignore[union-attr]
        self.rdata.extend(data + b"\x00")  # type: ignore[union-attr]
        self.strings[label] = value

    def _literal(self, value: str) -> str:
        # Keep a single immutable string object per literal value.
        for label, known in self.strings.items():
            if not label.startswith("lit.") or known != value:
                continue
            return label
        label = f"lit.{self.counter}"
        self.counter += 1
        self._add_string(label, value)
        return label

    def _unsupported(self, what: str) -> None:
        raise NativeUnsupported(f"原生后端首片暂不支持 {what}；X Studio 不会偷偷调用其他语言代替")

    def _type_ok(self, ty: XType) -> bool:
        return ty in (XType.INT, XType.STR, XType.BOOL)

    def _assert_type(self, ty: XType, what: str) -> None:
        if not self._type_ok(ty):
            self._unsupported(f"{what}（类型 {getattr(ty, 'value', ty)}）")

    def _global(self, name: str) -> int:
        return ARENA_END + self.globals[name] * 8

    def _scratch(self, index: int) -> int:
        # index 0 is the first temporary slot; scratch lives below locals.
        return -(self.local_count * 8 + (index + 1) * 8)

    def _push(self) -> int:
        slot = self.depth
        self.depth += 1
        if self.depth > SCRATCH // 8:
            self._unsupported("过深的嵌套表达式")
        return slot

    def _pop(self) -> None:
        self.depth -= 1

    # -- runtime ------------------------------------------------------
    def _runtime(self) -> None:
        """Emit the native runtime helpers into the same .text stream."""
        a = self.a
        assert a is not None
        messages = {
            "rt.err.add": "runtime error XRT01: int overflow in +; use loint\n",
            "rt.err.sub": "runtime error XRT01: int overflow in -; use loint\n",
            "rt.err.mul": "runtime error XRT01: int overflow in *; use loint\n",
            "rt.err.neg": "runtime error XRT01: int overflow in unary -; use loint\n",
            "rt.err.div0": "runtime error XRT02: int division by zero\n",
            "rt.err.mod0": "runtime error XRT02: int modulo by zero\n",
            "rt.err.oom": "runtime error XNAT01: native string arena exhausted\n",
        }
        for label, text in messages.items():
            self._add_string(label, text)

        # rt_alloc: RCX = byte count -> RAX = zeroed bump-allocation.
        a.label("rt_alloc")
        a.mov_rip(RAX, "arena.pos")
        a.mov_rr(R9, RAX)
        a.add_rr(RAX, RCX)
        a.mov_ri32(RDX, 7)
        a.add_rr(RAX, RDX)
        a.mov_ri(RDX, -8)
        a.and_rr(RAX, RDX)
        a.mov_ri(RDX, ARENA_SIZE)
        a.cmp_rr(RAX, RDX)
        a.jcc("a", "rt_oom")
        a.mov_rr(RDX, RAX)
        a.lea_rip(RCX, "arena.pos")
        a.mov_mr(RCX, 0, RDX)
        a.lea_rip(RAX, "arena.buf")
        a.add_rr(RAX, R9)
        a.ret()
        a.label("rt_oom")
        a.lea_rip(RCX, "rt.err.oom")
        a.jmp("rt_die")

        # rt_die: RCX = string header.  stderr bytes, then exit(4).
        a.label("rt_die")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(64)
        a.mov_mr(RBP, -8, RCX)
        a.mov_ri32(RCX, 0xFFFFFFF4)       # STDERR_HANDLE = -12 as DWORD
        a.call_rip("iat.GetStdHandle")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(R11, RBP, -8)
        a.mov_rr(RDX, R11)
        a.lea(RDX, RDX, 8)
        a.mov_rm(R8, R11, 0)
        a.lea(R9, RBP, -24)
        a.mov_mi32(RSP, 32, 0)
        a.mov_rm(RCX, RBP, -16)
        a.call_rip("iat.WriteFile")
        a.mov_ri32(RCX, 4)
        a.call_rip("iat.ExitProcess")
        a.leave()
        a.ret()

        # rt_print: RCX = string header; print bytes including embedded NULs + LF?
        # X strings are raw byte lengths; printif appends exactly one LF.
        a.label("rt_print")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(64)
        a.mov_mr(RBP, -8, RCX)
        a.mov_ri32(RCX, 0xFFFFFFF5)       # STD_OUTPUT_HANDLE = -11 as DWORD
        a.call_rip("iat.GetStdHandle")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(R11, RBP, -8)
        a.mov_rr(RDX, R11)
        a.lea(RDX, RDX, 8)
        a.mov_rm(R8, R11, 0)
        a.lea(R9, RBP, -24)
        a.mov_mi32(RSP, 32, 0)
        a.mov_rm(RCX, RBP, -16)
        a.call_rip("iat.WriteFile")
        a.leave()
        a.ret()

        # rt_put_lf: write the single LF without involving a C runtime.
        self._add_string("rt.lf", "\n")
        a.label("rt_put_lf")
        a.lea_rip(RCX, "rt.lf")
        a.jmp("rt_print")

        # rt_utf8_to_wide: RCX string header -> RAX zero-terminated UTF-16LE
        # buffer owned by the same native arena.  Used only at the Win32 UI
        # boundary; no Python or C runtime conversion is involved.
        a.label("rt_utf8_to_wide")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(128)
        a.mov_mr(RBP, -8, RCX)
        a.mov_rm(RAX, RCX, 0)
        a.inc_r(RAX)
        a.add_rr(RAX, RAX)
        a.mov_rr(RCX, RAX)
        a.call("rt_alloc")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(R8, RBP, -8)
        a.mov_rm(R9, R8, 0)
        a.inc_r(R9)
        a.mov_mr(RSP, 32, RAX)
        a.mov_mr(RSP, 40, R9)
        a.lea(R8, R8, 8)
        a.mov_ri32(RCX, 65001)             # CP_UTF8
        a.xor_rr(RDX, RDX)                 # no explicit MB_ flags
        a.call_rip("iat.MultiByteToWideChar")
        a.mov_rm(RAX, RBP, -16)
        a.leave()
        a.ret()

        # rt_uibox: RCX title header, RDX body header -> Win32 MessageBoxW.
        # It is a thin UI syscall boundary, not an X standard-library import.
        a.label("rt_uibox")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(96)
        a.mov_mr(RBP, -8, RCX)
        a.mov_mr(RBP, -16, RDX)
        a.mov_rm(RCX, RBP, -8)
        a.call("rt_utf8_to_wide")
        a.mov_mr(RBP, -24, RAX)
        a.mov_rm(RCX, RBP, -16)
        a.call("rt_utf8_to_wide")
        a.mov_mr(RBP, -32, RAX)
        a.xor_rr(RCX, RCX)                 # hwnd = NULL
        a.mov_rm(RDX, RBP, -32)            # body
        a.mov_rm(R8, RBP, -24)             # title
        a.mov_ri32(R9, 0x40)               # MB_OK | MB_ICONINFORMATION
        a.call_rip("iat.MessageBoxW")
        a.leave()
        a.ret()

        # rt_int_to_str: RCX signed int -> RAX pointer to {len, bytes}.
        a.label("rt_int_to_str")
        a.mov_rr(R10, RCX)                 # preserve the value across bump allocation
        a.push_r(R10)
        a.mov_ri32(RCX, 40)
        a.call("rt_alloc")
        a.pop_r(R10)
        a.xor_rr(R11, R11)
        a.test_rr(R10, R10)
        a.jcc("ge", "rt_its.pos")
        a.mov_ri32(R11, 1)
        a.neg_r(R10)
        a.label("rt_its.pos")
        a.mov_rr(R8, RAX)
        a.lea(R9, R8, 28)
        a.mov_ri32(RCX, 10)
        a.label("rt_its.digit")
        a.mov_rr(RAX, R10)
        a.cqo()
        a.idiv_r(RCX)
        a.emit(0x80, 0xC2, 0x30)          # add dl, '0'
        a.mov_mr8(R9, 0, RDX)
        a.mov_rr(R10, RAX)
        a.dec_r(R9)
        a.test_rr(R10, R10)
        a.jcc("ne", "rt_its.digit")
        a.test_rr(R11, R11)
        a.jcc("e", "rt_its.nosign")
        a.mov_al_imm(ord("-"))
        a.mov_mr8(R9, 0, RAX)
        a.dec_r(R9)
        a.label("rt_its.nosign")
        a.lea(RDX, R8, 28)
        a.sub_rr(RDX, R9)
        a.mov_mr(R8, 0, RDX)
        a.lea(R10, R8, 8)
        a.mov_rr(RCX, RDX)
        a.inc_r(R9)                    # source starts after the pre-digit slot
        a.label("rt_its.copy")
        a.mov_rm8(RAX, R9, 0)
        a.mov_mr8(R10, 0, RAX)
        a.inc_r(R9)
        a.inc_r(R10)
        a.dec_r(RCX)
        a.jcc("ne", "rt_its.copy")
        a.mov_rr(RAX, R8)
        a.ret()

        # rt_str_concat: RCX/RDX string headers -> RAX new owned string.
        a.label("rt_str_concat")
        a.mov_rr(R10, RCX)
        a.mov_rr(R11, RDX)
        a.mov_rm(R8, R10, 0)
        a.mov_rm(RDX, R11, 0)
        a.add_rr(R8, RDX)
        # Keep the raw byte length in the header, but reserve one trailing NUL
        # byte.  Win32 UTF-16 conversion needs a terminated input; otherwise a
        # length at an allocator boundary can read into the next allocation.
        a.lea(RCX, R8, 9)
        a.sub_rsp(8)                    # 16-byte stack alignment across the call
        a.call("rt_alloc")
        a.add_rsp(8)
        a.mov_mr(RAX, 0, R8)
        a.mov_rr(R8, RAX)
        a.lea(RDX, R8, 8)
        a.lea(R9, R10, 8)
        a.mov_rm(RCX, R10, 0)
        a.test_rr(RCX, RCX)
        a.jcc("e", "rt_sc.a_done")
        a.label("rt_sc.a")
        a.mov_rm8(RAX, R9, 0)
        a.mov_mr8(RDX, 0, RAX)
        a.inc_r(R9)
        a.inc_r(RDX)
        a.dec_r(RCX)
        a.jcc("ne", "rt_sc.a")
        a.label("rt_sc.a_done")
        a.lea(R9, R11, 8)
        a.mov_rm(RCX, R11, 0)
        a.test_rr(RCX, RCX)
        a.jcc("e", "rt_sc.b_done")
        a.label("rt_sc.b")
        a.mov_rm8(RAX, R9, 0)
        a.mov_mr8(RDX, 0, RAX)
        a.inc_r(R9)
        a.inc_r(RDX)
        a.dec_r(RCX)
        a.jcc("ne", "rt_sc.b")
        a.label("rt_sc.b_done")
        a.xor_rr(RAX, RAX)
        a.mov_mr8(RDX, 0, RAX)          # RDX now points at the byte after data
        a.mov_rr(RAX, R8)
        a.ret()

        # rt_str_eq: RCX, RDX -> RAX bool.
        a.label("rt_str_eq")
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RDX, 0)
        a.cmp_rr(R8, R9)
        a.jcc("ne", "rt_seq.false")
        a.lea(R10, RCX, 8)
        a.lea(R11, RDX, 8)
        a.test_rr(R8, R8)
        a.jcc("e", "rt_seq.true")
        a.label("rt_seq.loop")
        a.movzx_r32_rm8(RAX, R10, 0)
        a.movzx_r32_rm8(R9, R11, 0)
        a.cmp_rr(RAX, R9)
        a.jcc("ne", "rt_seq.false")
        a.inc_r(R10)
        a.inc_r(R11)
        a.dec_r(R8)
        a.jcc("ne", "rt_seq.loop")
        a.label("rt_seq.true")
        a.mov_ri32(RAX, 1)
        a.ret()
        a.label("rt_seq.false")
        a.xor_rr(RAX, RAX)
        a.ret()

        # Bounds-preserving integer helpers (closed [-2**32, +2**32] for int).
        for name, opcode, msg in (("rt_add_int", "add", "rt.err.add"),
                                  ("rt_sub_int", "sub", "rt.err.sub"),
                                  ("rt_mul_int", "mul", "rt.err.mul")):
            fail = name.replace("_int", "_fail")
            a.label(name)
            a.mov_rr(RAX, RCX)
            if opcode == "add":
                a.add_rr(RAX, RDX)
                a.jcc("o", fail)
            elif opcode == "sub":
                a.sub_rr(RAX, RDX)
                a.jcc("o", fail)
            else:
                a.imul_rr(RAX, RDX)
                a.jcc("o", fail)
            a.mov_ri(R10, INT_MAX)
            a.cmp_rr(RAX, R10)
            a.jcc("g", fail)
            a.mov_ri(R10, INT_MIN)
            a.cmp_rr(RAX, R10)
            a.jcc("l", fail)
            a.ret()
            a.label(fail)
            a.lea_rip(RCX, msg)
            a.jmp("rt_die")

        a.label("rt_neg_int")
        a.mov_rr(RAX, RCX)
        a.neg_r(RAX)
        a.jcc("o", "rt_neg_fail")
        a.mov_ri(R10, INT_MAX)
        a.cmp_rr(RAX, R10)
        a.jcc("g", "rt_neg_fail")
        a.mov_ri(R10, INT_MIN)
        a.cmp_rr(RAX, R10)
        a.jcc("l", "rt_neg_fail")
        a.ret()
        a.label("rt_neg_fail")
        a.lea_rip(RCX, "rt.err.neg")
        a.jmp("rt_die")

        a.label("rt_div_int")
        a.test_rr(RDX, RDX)
        a.jcc("e", "rt_div0")
        a.mov_rr(R11, RDX)
        a.mov_rr(RAX, RCX)
        a.cqo()
        a.idiv_r(R11)
        a.ret()
        a.label("rt_div0")
        a.lea_rip(RCX, "rt.err.div0")
        a.jmp("rt_die")

        a.label("rt_mod_int")
        a.test_rr(RDX, RDX)
        a.jcc("e", "rt_mod0")
        a.mov_rr(R11, RDX)
        a.mov_rr(RAX, RCX)
        a.cqo()
        a.idiv_r(R11)
        a.mov_rr(RAX, RDX)
        a.ret()
        a.label("rt_mod0")
        a.lea_rip(RCX, "rt.err.mod0")
        a.jmp("rt_die")

    # -- expressions --------------------------------------------------
    def _emit_expr(self, expr: IRExpr) -> None:
        a = self.a
        assert a is not None
        if isinstance(expr, IRIntConst):
            if expr.ty is not XType.INT:
                self._unsupported(f"{expr.ty.value} 常量")
            a.mov_ri(RAX, expr.value)
            return
        if isinstance(expr, IRStrConst):
            a.lea_rip(RAX, self._literal(expr.value))
            return
        if isinstance(expr, IRFloatConst):
            self._unsupported("浮点常量")
        if isinstance(expr, IRVar):
            self._assert_type(expr.ty, "变量")
            if self.current_locals is not None and expr.name in self.current_locals:
                a.mov_rm(RAX, RBP, -self.current_locals[expr.name])
            elif self.current_locals is None and expr.name in self.globals:
                a.mov_rip(RAX, "global." + expr.name)
            else:
                self._unsupported(f"变量 {expr.name}（或作用域外访问）")
            return
        if isinstance(expr, IRUnaryNeg):
            self._assert_type(expr.ty, "一元负号")
            if expr.ty is not XType.INT:
                self._unsupported("非 int 一元负号")
            self._emit_expr(expr.operand)
            a.mov_rr(RCX, RAX)
            a.call("rt_neg_int")
            return
        if isinstance(expr, IRBinary):
            self._assert_type(expr.ty, "二元表达式")
            if expr.op in ("+", "-", "*", "/", "%"):
                if expr.ty is XType.STR:
                    if expr.op != "+":
                        self._unsupported(f"字符串运算符 {expr.op}")
                    self._emit_expr(expr.left)
                    slot = self._push()
                    a.mov_mr(RBP, self._scratch(slot), RAX)
                    self._emit_expr(expr.right)
                    a.mov_rr(RDX, RAX)
                    a.mov_rm(RCX, RBP, self._scratch(slot))
                    self._pop()
                    a.call("rt_str_concat")
                    return
                if expr.ty is not XType.INT:
                    self._unsupported(f"{expr.ty.value} 运算")
                self._emit_expr(expr.left)
                slot = self._push()
                a.mov_mr(RBP, self._scratch(slot), RAX)
                self._emit_expr(expr.right)
                a.mov_rr(RDX, RAX)
                a.mov_rm(RCX, RBP, self._scratch(slot))
                self._pop()
                helper = {"+": "rt_add_int", "-": "rt_sub_int", "*": "rt_mul_int",
                          "/": "rt_div_int", "%": "rt_mod_int"}[expr.op]
                a.call(helper)
                return
            self._unsupported(f"运算符 {expr.op}")
        if isinstance(expr, IRCall):
            self._assert_type(expr.ty, "调用")
            self._emit_call(expr)
            return
        if isinstance(expr, IRIntToStr):
            self._assert_type(expr.value.ty, "整数转文本")
            if expr.value.ty is not XType.INT:
                self._unsupported("非 int 的整数转文本")
            self._emit_expr(expr.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_int_to_str")
            return
        if isinstance(expr, IRNumberToStr):
            self._unsupported("浮点转文本")
        if isinstance(expr, IRConvert):
            self._assert_type(expr.ty, "显式转换")
            if expr.ty is XType.INT and expr.value.ty is XType.INT:
                self._emit_expr(expr.value)
                return
            self._unsupported(f"{expr.value.ty.value} → {expr.ty.value} 转换")
        if isinstance(expr, IRCompare):
            self._emit_compare(expr)
            return
        self._unsupported(f"表达式节点 {type(expr).__name__}")

    def _emit_compare(self, expr: IRCompare) -> None:
        a = self.a
        assert a is not None
        if expr.left.ty is XType.STR or expr.right.ty is XType.STR:
            if expr.left.ty is not XType.STR or expr.right.ty is not XType.STR or expr.op not in ("==", "!="):
                self._unsupported("字符串比较")
            self._emit_expr(expr.left)
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_expr(expr.right)
            a.mov_rr(RDX, RAX)
            a.mov_rm(RCX, RBP, self._scratch(slot))
            self._pop()
            a.call("rt_str_eq")
            if expr.op == "!=":
                a.emit(0x34, 0x01)       # xor al, 1: canonical boolean inversion
            return
        if expr.left.ty is not XType.INT or expr.right.ty is not XType.INT:
            self._unsupported("非 int 数值比较（或混合类型）")
        self._emit_expr(expr.left)
        slot = self._push()
        a.mov_mr(RBP, self._scratch(slot), RAX)
        self._emit_expr(expr.right)
        a.mov_rr(RDX, RAX)
        a.mov_rm(RAX, RBP, self._scratch(slot))
        self._pop()
        a.cmp_rr(RAX, RDX)
        cond = {"==": "e", "!=": "ne", "<": "l", "<=": "le", ">": "g", ">=": "ge"}[expr.op]
        a.setcc_al(cond)
        a.movzx_eax_al()

    def _emit_call(self, expr: IRCall) -> None:
        a = self.a
        assert a is not None
        fn = self.functions.get(expr.name)
        if fn is None:
            self._unsupported(f"外部/未知函数 {expr.name}")
        if isinstance(fn, IRFunction):
            if len(expr.args) != len(fn.parameter_names):
                self._unsupported(f"{expr.name} 调用实参数量")
        elif isinstance(fn, IRSumFunction):
            if not (2 <= len(expr.args) <= 16):
                self._unsupported(f"{expr.name} 调用实参数量")
        base = self.depth
        for i, arg in enumerate(expr.args):
            self._assert_type(arg.ty, f"调用 {expr.name} 的参数")
            self._emit_expr(arg)
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
        for i, reg in enumerate(ARG_REGS[:min(4, len(expr.args))]):
            a.mov_rm(reg, RBP, self._scratch(base + i))
        extra = len(expr.args) - 4
        alloc = 0
        if extra > 0:
            alloc = align_up(32 + extra * 8, 16)
            a.sub_rsp(alloc)
            for j in range(extra):
                a.mov_rm(RAX, RBP, self._scratch(base + 4 + j))
                a.mov_mr(RSP, 32 + j * 8, RAX)
        a.mov_ri32(R10, len(expr.args))
        a.call("fn." + fn.name)
        if alloc:
            a.add_rsp(alloc)
        self.depth = base

    # -- statements ---------------------------------------------------
    def _store_var(self, name: str, ty: XType) -> None:
        a = self.a
        assert a is not None
        self._assert_type(ty, "赋值")
        if self.current_locals is not None and name in self.current_locals:
            a.mov_mr(RBP, -self.current_locals[name], RAX)
        elif self.current_locals is None and name in self.globals:
            a.lea_rip(R11, "global." + name)
            a.mov_mr(R11, 0, RAX)
        else:
            self._unsupported(f"赋值目标 {name}")

    def _emit_stmt(self, stmt: IRStmt) -> None:
        a = self.a
        assert a is not None
        assert self.return_label is not None
        if isinstance(stmt, IRAssign):
            self._assert_type(stmt.ty, "赋值")
            self._emit_expr(stmt.expression)
            self._store_var(stmt.name, stmt.ty)
            return
        if isinstance(stmt, IRPrint):
            if stmt.value.ty is XType.STR:
                self._emit_expr(stmt.value)
            elif stmt.value.ty is XType.INT:
                self._emit_expr(stmt.value)
                a.mov_rr(RCX, RAX)
                a.call("rt_int_to_str")
            else:
                self._unsupported(f"printif 的 {stmt.value.ty.value} 输出")
            a.mov_rr(RCX, RAX)
            a.call("rt_print")
            a.call("rt_put_lf")
            return
        if isinstance(stmt, IRShowMessage):
            if stmt.title.ty is not XType.STR or stmt.body.ty is not XType.STR:
                self._unsupported("uibox 非 str 参数")
            self._emit_expr(stmt.title)
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_expr(stmt.body)
            a.mov_rr(RDX, RAX)
            a.mov_rm(RCX, RBP, self._scratch(slot))
            self._pop()
            a.call("rt_uibox")
            return
        if isinstance(stmt, IRIf):
            end = self._fresh("if.end")
            for condition, body in stmt.branches:
                nxt = self._fresh("if.next")
                self._emit_compare(condition)
                a.test_rr(RAX, RAX)
                a.jcc("e", nxt)
                for child in body:
                    self._emit_stmt(child)
                a.jmp(end)
                a.label(nxt)
            for child in stmt.else_body:
                self._emit_stmt(child)
            a.label(end)
            return
        if isinstance(stmt, IRWhile):
            start = self._fresh("while.start")
            end = self._fresh("while.end")
            a.label(start)
            self._emit_compare(stmt.condition)
            a.test_rr(RAX, RAX)
            a.jcc("e", end)
            for child in stmt.body:
                self._emit_stmt(child)
            a.jmp(start)
            a.label(end)
            return
        if isinstance(stmt, IRReturn):
            self._assert_type(stmt.value.ty, "返回值")
            self._emit_expr(stmt.value)
            a.jmp(self.return_label)
            return
        self._unsupported(f"语句节点 {type(stmt).__name__}")

    # -- functions and module ----------------------------------------
    def _function_body_layout(self, fn: IRSumFunction | IRFunction) -> tuple[dict[str, int], int]:
        if isinstance(fn, IRFunction):
            slots = 0
            names: list[tuple[str, XType]] = list(zip(fn.parameter_names, fn.parameter_types))
            names += list(fn.locals)
        else:
            names = [("a", XType.INT), ("b", XType.INT)]
            for i in range(2, 16):
                names.append((f"__rest_{i}", XType.INT))
            names.extend((("__count", XType.INT), ("__acc", XType.INT)))
            slots = 0
        locals_map: dict[str, int] = {}
        for name, ty in names:
            self._assert_type(ty, f"函数 {fn.name} 的局部变量 {name}")
            slots += 1
            locals_map[name] = slots * 8
        return locals_map, slots

    def _emit_sum_function(self, fn: IRSumFunction) -> None:
        a = self.a
        assert a is not None
        if fn.parameter_types != ("int", "int") or not fn.variadic or fn.target != fn.name:
            self._unsupported("变参求和函数的形状")
        self._enter_function(fn)
        assert self.current_locals is not None
        # Save all incoming arguments (first four in registers, rest on stack).
        for i in range(16):
            if i < 4:
                a.mov_mr(RBP, -self.current_locals[f"__rest_{i}" if i >= 2 else ("a" if i == 0 else "b")], ARG_REGS[i])
            else:
                a.mov_rm(RAX, RBP, 48 + (i - 4) * 8)  # past return/saved-rbp/shadow
                a.mov_mr(RBP, -self.current_locals[f"__rest_{i}"], RAX)
        # Preserve the incoming count (R10) before evaluating the body.
        a.mov_mr(RBP, -self.current_locals["__count"], R10)
        self._emit_expr(fn.expression)
        a.mov_mr(RBP, -self.current_locals["__acc"], RAX)
        for i in range(2, 16):
            skip = self._fresh("sum.skip")
            a.mov_rm(R10, RBP, -self.current_locals["__count"])
            a.mov_ri32(R11, i)
            a.cmp_rr(R10, R11)
            a.jcc("le", skip)
            a.mov_rm(RCX, RBP, -self.current_locals["__acc"])
            a.mov_rm(RDX, RBP, -self.current_locals[f"__rest_{i}"])
            a.call("rt_add_int")
            a.mov_mr(RBP, -self.current_locals["__acc"], RAX)
            a.label(skip)
        a.mov_rm(RAX, RBP, -self.current_locals["__acc"])
        a.jmp(self.return_label)  # type: ignore[arg-type]
        self._exit_function()

    def _emit_value_function(self, fn: IRFunction) -> None:
        a = self.a
        assert a is not None
        self._assert_type(fn.return_type, f"{fn.name} 返回类型")
        self._enter_function(fn)
        assert self.current_locals is not None
        for i, name in enumerate(fn.parameter_names):
            if i < 4:
                a.mov_mr(RBP, -self.current_locals[name], ARG_REGS[i])
            else:
                a.mov_rm(RAX, RBP, 48 + (i - 4) * 8)
                a.mov_mr(RBP, -self.current_locals[name], RAX)
        for child in fn.body:
            self._emit_stmt(child)
        # Sema guarantees a return on every path; keep a deterministic fallback.
        a.xor_rr(RAX, RAX)
        self._exit_function()

    def _enter_function(self, fn: IRSumFunction | IRFunction) -> None:
        a = self.a
        assert a is not None
        locals_map, slots = self._function_body_layout(fn)
        self.current_locals = locals_map
        self.local_count = slots
        self.current_function = fn
        self.depth = 0
        self.return_label = self._fresh("return")
        self.frame_size = align_up(self.local_count * 8 + SCRATCH + 32, 16)
        a.label("fn." + fn.name)
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(self.frame_size)
        # Match the C++ backend's zero-initialized local slots.  The language
        # has no definite-assignment check, so reading a slot before its first
        # assignment is legal and must not expose stale stack bytes.
        a.xor_rr(RAX, RAX)
        local_types: dict[str, XType] = {}
        if isinstance(fn, IRFunction):
            local_types.update(zip(fn.parameter_names, fn.parameter_types))
            local_types.update(fn.locals)
        for name, offset in self.current_locals.items():
            if local_types.get(name) is XType.STR:
                # A string slot stores a pointer to an 8-byte length header;
                # clearing it to null is not a valid empty string.
                a.lea_rip(R10, "rt.empty")
                a.mov_mr(RBP, -offset, R10)
            else:
                a.mov_mr(RBP, -offset, RAX)

    def _exit_function(self) -> None:
        a = self.a
        assert a is not None
        assert self.return_label is not None
        a.label(self.return_label)
        a.leave()
        a.ret()
        self.current_locals = None
        self.current_function = None
        self.return_label = None
        self.depth = 0

    def _script(self, module: IRModule) -> bytes:
        a = Asm()
        self.a = a
        imports = build_imports()
        self.imports = imports
        self.rdata = bytearray(imports.raw)
        self.rdata_labels = dict(imports.labels)
        # A valid empty string header for zero-initialized str storage.
        self._add_string("rt.empty", "")
        self.strings = {}
        self.functions = {fn.name: fn for fn in module.functions}
        self.globals = {name: i for i, (name, _ty) in enumerate(module.symbols)}
        self.current_locals = None
        self.current_function = None
        self.return_label = None
        self.depth = 0
        self.counter = 0

        for name, ty in module.symbols:
            self._assert_type(ty, f"全局变量 {name}")
        for fn in module.functions:
            if isinstance(fn, IRSumFunction):
                # Layout check upfront.
                self._function_body_layout(fn)
            else:
                self._assert_type(fn.return_type, f"{fn.name} 返回类型")
                self._function_body_layout(fn)

        # Entry point (top-level statements execute in source order).
        self.local_count = 0
        self.depth = 0
        a.label("entry")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(align_up(32 + SCRATCH, 16))
        # Zero-filled storage is valid for numbers; str slots must instead
        # point at a valid empty-string header.
        for name, ty in module.symbols:
            if ty is XType.STR:
                a.lea_rip(R11, "global." + name)
                a.lea_rip(RAX, "rt.empty")
                a.mov_mr(R11, 0, RAX)
        self.return_label = "entry.ret"
        for stmt in module.statements:
            self._emit_stmt(stmt)
        a.label("entry.ret")
        # Raw PE entry is not a C function: after user Win32 calls (notably
        # MessageBoxW) finish the thread by the documented process exit API.
        # This also keeps normal console programs from depending on a C
        # runtime's process teardown path.
        a.xor_rr(RCX, RCX)
        a.call_rip("iat.ExitProcess")

        for fn in module.functions:
            if isinstance(fn, IRSumFunction):
                self._emit_sum_function(fn)
            else:
                self._emit_value_function(fn)
        self._runtime()

        rdata = finalize_imports(imports, 0)  # placeholder; patched below after RVAs
        # We need RVAs for linking; they depend only on code length and sizes.
        # First link the code against provisional RVAs, then use those RVAs in
        # the final import bytes. A second pass links with the final RVAs.
        code_len = len(a.buf)
        headers_raw = align_up(4 + 20 + 240 + 40 * 3, 0x200)
        text_rva = 0x1000
        rdata_rva = align_up(text_rva + code_len, 0x1000)
        rdata_len = len(self.rdata)
        data_rva = align_up(rdata_rva + rdata_len, 0x1000)
        external = {name: rdata_rva + off for name, off in self.rdata_labels.items()}
        external["arena.pos"] = data_rva + ARENA_POS
        external["arena.buf"] = data_rva + ARENA_BUF
        for name in self.globals:
            external["global." + name] = data_rva + self._global(name)
        # Fix the import descriptors using actual rdata RVA.  finalize_imports
        # works on the pristine import bytes, which are the prefix of rdata.
        fixed_import_prefix = finalize_imports(imports, rdata_rva)
        if len(fixed_import_prefix) != len(imports.raw):
            raise AssertionError("import-table length changed")
        self.rdata[:len(fixed_import_prefix)] = fixed_import_prefix
        code = a.link(text_rva, external)
        data_size = align_up(ARENA_END + len(self.globals) * 8, 0x1000)
        return write_pe_bytes(code, bytes(self.rdata), data_size, a.labels["entry"],
                              rdata_rva, len(self.rdata), rdata_rva + imports.iat_rva,
                              imports.iat_size, console=not module.uses_gui)


def write_pe_bytes(code: bytes, rdata: bytes, data_size: int, entry_offset: int,
                   rdata_rva: int, rdata_len: int, iat_rva: int, iat_size: int,
                   *, console: bool = True) -> bytes:
    """Small wrapper around write_pe that returns bytes instead of writing."""
    import uuid
    temp = ROOT / ".tmp"
    temp.mkdir(parents=True, exist_ok=True)
    tag = uuid.uuid4().hex
    path = temp / f"xnative-{tag}.exe"
    try:
        write_pe(path, code, rdata, data_size, entry_offset, rdata_rva, rdata_len,
                 iat_rva, iat_size, console=console)
        return path.read_bytes()
    finally:
        path.unlink(missing_ok=True)
