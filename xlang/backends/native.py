"""Native x86-64 backend for the first X subset.

The compiler seed is Python, but a successful native build launches no C/C++
compiler and embeds no Python interpreter.  The backend consumes the typed
X IR and writes Win64 machine code plus a PE32+ executable.  The generated
program talks only to Windows kernel32/user32, with its own checked integer
arithmetic, strings, integer formatting and bump allocator in machine code.

Current verified scope: ``int`` and ``loint``, ``str`` and comparison
booleans; checked arithmetic, branches, while, recursion, value-returning dif,
the legacy variadic checked-sum dif, strict UTF-8 line input through
``scunif``/``ifinput`` with a dynamically grown native buffer, and ``uibox``
through the Windows API.
The wider ``loint`` values are represented by immutable signed 128-bit boxes
and their arithmetic/formatting/division are emitted here as x86-64 machine
code.  Other numeric types are rejected with a clear NativeUnsupported error,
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
    IRIntConst, IRFloatConst, IRStrConst, IRBoolConst, IRVar, IRUnaryNeg,
    IRUnaryNot, IRLogical, IRBinary,
    IRCall, IRConvert, IRIntToStr, IRNumberToStr, IRBoolToStr, IRStrQuote,
    IRStrLen, IRCompare, IRAssign,
    IRListLiteral, IRListLen, IRListIndex, IRListToStr, IRAnyToStr,
    IRListAppend, IRListSet,
    IRPrint, IRLink, IRShowMessage, IRIf, IRWhile, IRFor, IRBreak, IRContinue,
    IRReturn, IRExprStmt, XType, FLOAT_TYPES, PRINTABLE_TYPES,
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
JSON_MAX_DEPTH = 1024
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
        self.loint_literals: dict[int, str] = {}
        self.globals: dict[str, int] = {}
        self.functions: dict[str, IRSumFunction | IRFunction] = {}
        self.current_locals: dict[str, int] | None = None
        self.current_function: IRSumFunction | IRFunction | None = None
        self.return_label: str | None = None
        self.frame_size = 0
        self.local_count = 0
        self.depth = 0
        self.counter = 0
        # (break label, continue label, for binder or None, bound scratch or None)
        self.loops: list[tuple[str, str, str | None, int | None]] = []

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

    def _add_loint(self, label: str, value: int) -> None:
        """Append an immutable little-endian signed 128-bit constant."""
        if label in self.rdata_labels:
            return
        while len(self.rdata) % 8:  # type: ignore[union-attr]
            self.rdata.append(0)  # type: ignore[union-attr]
        self.rdata_labels[label] = len(self.rdata)  # type: ignore[arg-type]
        self.rdata.extend(value.to_bytes(16, "little", signed=True))  # type: ignore[union-attr]

    def _loint_literal(self, value: int) -> str:
        label = self.loint_literals.get(value)
        if label is None:
            label = f"loint.{len(self.loint_literals)}"
            self.loint_literals[value] = label
            self._add_loint(label, value)
        return label

    def _unsupported(self, what: str) -> None:
        raise NativeUnsupported(f"原生后端首片暂不支持 {what}；X Studio 不会偷偷调用其他语言代替")

    def _type_ok(self, ty: XType) -> bool:
        return ty in (XType.INT, XType.LOINT, XType.FLOAT, XType.FLOATS,
                      XType.DOUBLE, XType.STR, XType.BOOL, XType.LIST, XType.ANY,
                      XType.UNIT)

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
            "rt.err.oom": "runtime error XNAT01: native arena exhausted\n",
            "rt.err.loint.add": "runtime error XRT04: loint overflow in +\n",
            "rt.err.loint.sub": "runtime error XRT04: loint overflow in -\n",
            "rt.err.loint.mul": "runtime error XRT04: loint overflow in *\n",
            "rt.err.loint.neg": "runtime error XRT04: loint overflow in neg\n",
            "rt.err.loint.div0": "runtime error XRT02: int loint division by zero\n",
            "rt.err.loint.mod0": "runtime error XRT02: int loint modulo by zero\n",
            "rt.err.loint.to_int": "runtime error XRT04: int overflow in conversion\n",
            "rt.err.loint.conv": "runtime error XRT04: loint overflow in conversion\n",
            "rt.err.input_io": "runtime error XNAT03: standard input read failed\n",
            "rt.err.input_utf8": "runtime error XNAT04: invalid UTF-8 on standard input\n",
            "rt.err.list.index": "runtime error XNAT05: list index out of range\n",
            "rt.err.list.tag": "runtime error XNAT06: unknown list element tag\n",
            "rt.err.json.string": "runtime error XNAT07: invalid JSON string literal\n",
            "rt.err.boot.index": "runtime error XNAT08: bootstrap byte index out of range\n",
            "rt.err.boot.anyint": "runtime error XNAT09: bootstrap int(value) expects an int list element\n",
            "rt.err.boot.bytes": "runtime error XNAT10: bootstrap bytes requires int elements in 0..255\n",
            "rt.err.boot.io": "runtime error XNAT11: bootstrap file I/O failed\n",
            "rt.err.boot.size": "runtime error XNAT12: bootstrap file too large or invalid size\n",
        }
        for kind in ("float", "floats", "double"):
            for suffix, operation in (("add", "+"), ("sub", "-"), ("mul", "*"),
                                      ("div", "/"), ("neg", "neg"),
                                      ("zero", "division by zero"),
                                      ("conv", "conversion")):
                messages[f"rt.err.{kind}.{suffix}"] = (
                    f"runtime error XRT04: {kind} overflow in {operation}\n"
                )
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

        # rt_read_line: no arguments -> RAX string header.  Read standard input
        # one byte at a time through Win32 ReadFile, growing the string in the
        # native arena as needed (there is no fixed per-line length cap beyond
        # arena capacity).  LF terminates a line and is excluded.  A CR directly
        # before that LF is also excluded; a CR at EOF is data.  EOF with no
        # bytes returns an empty string.  A failed read is an I/O error, and a
        # non-empty result is checked as strict UTF-8 by the Windows API.  Both
        # failures terminate the program with exit code 4 and never return a
        # partial line.
        a.label("rt_read_line")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(128)
        a.mov_ri32(RCX, 4105)              # {len, 4096-byte initial buffer, NUL}
        a.call("rt_alloc")
        a.mov_mr(RBP, -8, RAX)             # string header
        a.xor_rr(R11, R11)
        a.mov_mr(RAX, 0, R11)              # length starts at zero
        a.mov_mr(RBP, -32, R11)            # current data length
        a.mov_ri32(RCX, 4096)
        a.mov_mr(RBP, -40, RCX)            # current data capacity
        a.mov_mr(RBP, -48, R11)            # saw terminating LF?
        a.mov_ri32(RCX, 0xFFFFFFF6)        # STD_INPUT_HANDLE = -10 as DWORD
        a.call_rip("iat.GetStdHandle")
        a.mov_mr(RBP, -16, RAX)            # stdin handle
        a.mov_ri(RDX, -1)                  # INVALID_HANDLE_VALUE
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_read_line.io_error")
        a.xor_rr(R11, R11)
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_read_line.io_error")
        a.label("rt_read_line.more")
        a.mov_rm(RAX, RBP, -32)
        a.mov_rm(RDX, RBP, -40)
        a.cmp_rr(RAX, RDX)
        a.jcc("ae", "rt_read_line.grow")
        a.label("rt_read_line.read")
        a.xor_rr(R11, R11)
        a.mov_mr(RBP, -24, R11)            # DWORD bytesRead, upper half zero
        a.mov_rm(R11, RBP, -8)
        a.lea(R11, R11, 8)
        a.mov_rm(RDX, RBP, -32)
        a.add_rr(R11, RDX)                 # destination = header.data + len
        a.mov_rm(RCX, RBP, -16)
        a.mov_rr(RDX, R11)
        a.mov_ri32(R8, 1)
        a.lea(R9, RBP, -24)
        a.xor_rr(RAX, RAX)
        a.mov_mr(RSP, 32, RAX)             # lpOverlapped = NULL (shadow slot)
        a.call_rip("iat.ReadFile")
        a.test_rr(RAX, RAX)
        a.jcc("ne", "rt_read_line.read_ok")
        a.call_rip("iat.GetLastError")
        a.mov_ri32(RDX, 109)                # ERROR_BROKEN_PIPE: clean pipe EOF
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_read_line.eof")
        a.mov_ri32(RDX, 38)                 # ERROR_HANDLE_EOF: clean file EOF
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_read_line.eof")
        a.jmp("rt_read_line.io_error")
        a.label("rt_read_line.read_ok")
        a.mov_rm(RAX, RBP, -24)
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_read_line.eof")
        a.mov_rm(R11, RBP, -8)
        a.lea(R11, R11, 8)
        a.mov_rm(RDX, RBP, -32)
        a.add_rr(R11, RDX)
        a.movzx_r32_rm8(RAX, R11, 0)
        a.mov_ri32(RDX, 10)                 # LF terminates the line, excluded
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_read_line.lf")
        a.mov_rm(RDX, RBP, -32)
        a.inc_r(RDX)
        a.mov_mr(RBP, -32, RDX)
        a.jmp("rt_read_line.more")
        a.label("rt_read_line.lf")
        a.mov_ri32(RDX, 1)
        a.mov_mr(RBP, -48, RDX)
        a.jmp("rt_read_line.finish")
        a.label("rt_read_line.eof")
        a.label("rt_read_line.finish")
        a.mov_rm(R11, RBP, -8)
        a.mov_rm(RDX, RBP, -32)
        a.mov_rm(RAX, RBP, -48)            # only LF-terminated CRLF loses its CR
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_read_line.store_len")
        a.test_rr(RDX, RDX)
        a.jcc("e", "rt_read_line.store_len")
        a.lea(R11, R11, 8)
        a.mov_rr(R9, R11)
        a.add_rr(R9, RDX)
        a.movzx_r32_rm8(RAX, R9, -1)
        a.mov_ri32(RCX, 13)
        a.cmp_rr(RAX, RCX)
        a.jcc("ne", "rt_read_line.store_len")
        a.dec_r(RDX)
        a.mov_mr(RBP, -32, RDX)
        a.label("rt_read_line.store_len")
        a.mov_rm(R11, RBP, -8)
        a.mov_rm(RDX, RBP, -32)
        a.mov_mr(R11, 0, RDX)             # raw byte length excludes line ending
        a.lea(R11, R11, 8)
        a.add_rr(R11, RDX)
        a.xor_rr(RAX, RAX)
        a.mov_mr8(R11, 0, RAX)             # NUL sentinel for UTF-16 conversion
        a.test_rr(RDX, RDX)
        a.jcc("e", "rt_read_line.ok")
        a.mov_rm(R8, RBP, -8)
        a.lea(R8, R8, 8)
        a.mov_rm(R9, RBP, -32)
        a.mov_ri32(RCX, 65001)             # CP_UTF8
        a.mov_ri32(RDX, 8)                 # MB_ERR_INVALID_CHARS
        a.xor_rr(RAX, RAX)
        a.mov_mr(RSP, 32, RAX)             # lpWideCharStr = NULL (validate only)
        a.mov_mr(RSP, 40, RAX)             # cchWideChar = 0
        a.call_rip("iat.MultiByteToWideChar")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_read_line.utf8_error")
        a.label("rt_read_line.ok")
        a.mov_rm(RAX, RBP, -8)
        a.leave()
        a.ret()
        a.label("rt_read_line.grow")
        a.mov_rm(R10, RBP, -40)
        a.add_rr(R10, R10)                 # double capacity; allocation is checked
        a.mov_mr(RBP, -40, R10)
        a.mov_rr(RCX, R10)
        a.mov_ri32(R9, 9)                  # header + data + trailing NUL
        a.add_rr(RCX, R9)
        a.call("rt_alloc")
        a.mov_mr(RBP, -64, RAX)            # new string header
        a.xor_rr(R10, R10)
        a.label("rt_read_line.copy")
        a.mov_rm(R9, RBP, -8)
        a.add_rr(R9, R10)
        a.movzx_r32_rm8(RAX, R9, 8)
        a.mov_rm(R8, RBP, -64)
        a.add_rr(R8, R10)
        a.mov_mr8(R8, 8, RAX)
        a.inc_r(R10)
        a.mov_rm(RDX, RBP, -32)
        a.cmp_rr(R10, RDX)
        a.jcc("b", "rt_read_line.copy")
        a.mov_rm(RAX, RBP, -64)
        a.mov_mr(RBP, -8, RAX)
        a.jmp("rt_read_line.more")
        a.label("rt_read_line.io_error")
        # Tail-call convention: discard this frame before entering rt_die so
        # the Win32 calls in the fatal diagnostic keep a properly aligned stack.
        a.leave()
        a.lea_rip(RCX, "rt.err.input_io")
        a.jmp("rt_die")
        a.label("rt_read_line.utf8_error")
        a.leave()
        a.lea_rip(RCX, "rt.err.input_utf8")
        a.jmp("rt_die")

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

        # rt_str_len: RCX string header -> RAX Unicode scalar-value count.
        # X strings are strict UTF-8, so each scalar starts at one byte whose
        # top two bits are not the continuation marker 10xxxxxx.  This counts
        # code points, not UTF-8 bytes, UTF-16 code units or grapheme clusters.
        a.label("rt_str_len")
        a.mov_rm(R8, RCX, 0)
        a.lea(R9, RCX, 8)
        a.xor_rr(RAX, RAX)
        a.test_rr(R8, R8)
        a.jcc("e", "rt_slen.done")
        a.label("rt_slen.loop")
        a.movzx_r32_rm8(R10, R9, 0)
        a.mov_ri32(R11, 0xC0)
        a.and_rr(R10, R11)
        a.mov_ri32(R11, 0x80)
        a.cmp_rr(R10, R11)
        a.jcc("e", "rt_slen.cont")
        a.inc_r(RAX)
        a.label("rt_slen.cont")
        a.inc_r(R9)
        a.dec_r(R8)
        a.jcc("ne", "rt_slen.loop")
        a.label("rt_slen.done")
        a.ret()

        # X-0.1.5 cyclic int arithmetic.  The closed domain is
        # [-L, +L], L = 2**32, so it is arithmetic modulo M = 2*L+1.
        # +, -, * and unary minus always remain representable; only an
        # assignment outside the domain remains an error (checked by the
        # ordinary assignment conversion path).
        int_modulus = 2 * INT_MAX + 1  # 2**33 + 1
        for name, opcode in (("rt_add_int", "add"), ("rt_sub_int", "sub")):
            high = name + ".high"
            low = name + ".low"
            done = name + ".done"
            a.label(name)
            a.mov_rr(RAX, RCX)
            if opcode == "add":
                a.add_rr(RAX, RDX)
            else:
                a.sub_rr(RAX, RDX)
            a.mov_ri(R10, INT_MAX)
            a.cmp_rr(RAX, R10)
            a.jcc("g", high)
            a.mov_ri(R10, INT_MIN)
            a.cmp_rr(RAX, R10)
            a.jcc("l", low)
            a.jmp(done)
            a.label(high)
            a.mov_ri(R10, int_modulus)
            a.sub_rr(RAX, R10)
            a.jmp(done)
            a.label(low)
            a.mov_ri(R10, int_modulus)
            a.add_rr(RAX, R10)
            a.label(done)
            a.ret()

        # Multiplication uses the magnitude and the identity
        # 2**33 == -1 (mod 2**33+1).  For an unsigned 128-bit product
        # P = r + h*2**33 with r < 2**33, P mod M == r-h.  The unsigned
        # correction is in [-(2**31), 2**33), so one add and one optional
        # canonical-range subtraction suffice.
        a.label("rt_mul_int")
        a.mov_rr(R9, RCX)
        a.xor_rr(R9, RDX)
        a.sar_imm(R9, 63)              # R9 = -1 iff the product is negative
        a.mov_rr(RAX, RCX)
        a.test_rr(RAX, RAX)
        a.jcc("ns", "rt_mul_int.amag")
        a.neg_r(RAX)
        a.label("rt_mul_int.amag")
        a.mov_rr(R11, RDX)
        a.test_rr(R11, R11)
        a.jcc("ns", "rt_mul_int.bmag")
        a.neg_r(R11)
        a.label("rt_mul_int.bmag")
        a.mul_r(R11)                   # RDX:RAX = |a|*|b|, both <= 2**32
        a.mov_rr(R10, RAX)
        a.shr_imm(R10, 33)             # low part of h
        a.shl_imm(RDX, 31)             # product high word is at most 1
        a.or_rr(R10, RDX)              # h = P >> 33
        a.mov_ri(R8, (1 << 33) - 1)
        a.and_rr(RAX, R8)              # r = P & (2**33-1)
        a.sub_rr(RAX, R10)             # magnitude residue, possibly < 0
        a.jcc("ns", "rt_mul_int.nonneg")
        a.mov_ri(R8, int_modulus)
        a.add_rr(RAX, R8)
        a.label("rt_mul_int.nonneg")
        a.mov_ri(R10, INT_MAX)
        a.cmp_rr(RAX, R10)
        a.jcc("le", "rt_mul_int.canonical")
        a.mov_ri(R10, int_modulus)
        a.sub_rr(RAX, R10)             # residues above L are negative
        a.label("rt_mul_int.canonical")
        a.test_rr(R9, R9)
        a.jcc("e", "rt_mul_int.done")
        a.neg_r(RAX)
        a.label("rt_mul_int.done")
        a.ret()

        # Symmetric closed domain: negating any valid int stays in range.
        a.label("rt_neg_int")
        a.mov_rr(RAX, RCX)
        a.neg_r(RAX)
        a.ret()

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

        # -- signed 128-bit loint helpers -----------------------------
        # A loint value is a pointer to two little-endian 64-bit words.  All
        # boxes are immutable and allocated from the same native bump arena as
        # strings; no host representation or runtime is involved.
        def neg128(low: int, high: int) -> None:
            # two's complement: ~value + 1, with the carry crossing the word.
            a.mov_ri(R10, -1)
            a.xor_rr(low, R10)
            a.xor_rr(high, R10)
            a.mov_ri32(R11, 1)
            a.add_rr(low, R11)
            a.mov_ri32(R11, 0)
            a.adc_rr(high, R11)

        def check_loint(low: int, high: int, fail: str) -> None:
            # Closed range [-2**64, +2**64] in signed 128-bit two's complement:
            # high in {-1,0} allows any low; high == 1 requires low == 0.
            a.mov_ri32(R10, 1)
            a.cmp_rr(high, R10)
            a.jcc("g", fail)
            a.mov_ri(R10, -1)
            a.cmp_rr(high, R10)
            a.jcc("l", fail)
            ok = self._fresh("loint.range.ok")
            a.mov_ri32(R10, 1)
            a.cmp_rr(high, R10)
            a.jcc("ne", ok)
            a.test_rr(low, low)
            a.jcc("ne", fail)
            a.label(ok)

        def wrap_loint_cyclic(low: int, high: int) -> None:
            """Reduce a signed 128-bit value in [-2**65, +2**65] modulo
            2**65+1 into the closed canonical range [-2**64, +2**64]."""
            high_side = self._fresh("loint.cyc.high")
            low_side = self._fresh("loint.cyc.low")
            done = self._fresh("loint.cyc.done")
            a.mov_ri32(R10, 1)
            a.cmp_rr(high, R10)
            a.jcc("g", high_side)
            a.jcc("l", low_side)
            a.test_rr(low, low)
            a.jcc("e", done)           # exactly +2**64
            a.label(high_side)         # high==1,low>0 or high>=2
            a.mov_ri32(R10, 1)
            a.sub_rr(low, R10)
            a.mov_ri32(R11, 2)         # M = 2**65+1 = (2,1) in base 2**64
            a.sbb_rr(high, R11)
            a.jmp(done)
            a.label(low_side)
            a.mov_ri(R10, -1)
            a.cmp_rr(high, R10)
            a.jcc("ge", done)          # high==-1: still >= -2**64
            a.mov_ri32(R10, 1)
            a.add_rr(low, R10)
            a.mov_ri32(R11, 2)
            a.adc_rr(high, R11)
            a.label(done)

        def store_boxed_result(prefix: str) -> None:
            # R8:R9 is the final signed 128-bit value; return a fresh box.
            a.mov_mr(RBP, -8, R8)
            a.mov_mr(RBP, -16, R9)
            a.mov_ri32(RCX, 16)
            a.call("rt_alloc")
            a.mov_rm(R10, RBP, -8)
            a.mov_mr(RAX, 0, R10)
            a.mov_rm(R10, RBP, -16)
            a.mov_mr(RAX, 8, R10)
            a.leave()
            a.ret()
            a.label(prefix)

        for op, mnemonic, msg in (
            ("add", "add", "rt.err.loint.add"),
            ("sub", "sub", "rt.err.loint.sub"),
        ):
            name = "rt_loint_" + op
            fail = name + ".fail"
            a.label(name)
            a.push_r(RBP)
            a.mov_rr(RBP, RSP)
            a.sub_rsp(32)
            a.mov_rm(R8, RCX, 0)
            a.mov_rm(R9, RCX, 8)
            a.mov_rm(R10, RDX, 0)
            a.mov_rm(R11, RDX, 8)
            if mnemonic == "add":
                a.add_rr(R8, R10)
                a.adc_rr(R9, R11)
            else:
                a.sub_rr(R8, R10)
                a.sbb_rr(R9, R11)
            wrap_loint_cyclic(R8, R9)
            store_boxed_result(fail)

        # rt_loint_from_i64: RCX signed int -> boxed signed 128-bit value.
        a.label("rt_loint_from_i64")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(32)
        a.mov_rr(R10, RCX)
        a.sar_imm(R10, 63)
        a.mov_mr(RBP, -8, RCX)
        a.mov_mr(RBP, -16, R10)
        a.mov_ri32(RCX, 16)
        a.call("rt_alloc")
        a.mov_rm(R10, RBP, -8)
        a.mov_mr(RAX, 0, R10)
        a.mov_rm(R10, RBP, -16)
        a.mov_mr(RAX, 8, R10)
        a.leave()
        a.ret()

        # rt_loint_to_int: checked narrowing from loint to closed ±2**32 int.
        a.label("rt_loint_to_int")
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        a.test_rr(R9, R9)
        a.jcc("ne", "rt_lti.negative")
        a.mov_ri(R10, INT_MAX)
        a.cmp_rr(R8, R10)
        a.jcc("a", "rt_lti.fail")
        a.mov_rr(RAX, R8)
        a.ret()
        a.label("rt_lti.negative")
        a.mov_ri(R10, -1)
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_lti.fail")
        a.mov_ri(R10, INT_MIN)
        a.cmp_rr(R8, R10)
        a.jcc("b", "rt_lti.fail")
        a.mov_rr(RAX, R8)
        a.ret()
        a.label("rt_lti.fail")
        a.lea_rip(RCX, "rt.err.loint.to_int")
        a.jmp("rt_die")

        # rt_loint_neg: RCX box -> RAX box of the checked negation.
        a.label("rt_loint_neg")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(32)
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        neg128(R8, R9)
        check_loint(R8, R9, "rt_loint_neg.fail")
        store_boxed_result("rt_loint_neg.fail")
        a.lea_rip(RCX, "rt.err.loint.neg")
        a.leave()
        a.jmp("rt_die")

        # Signed loint multiplication modulo M=2**65+1.  Magnitudes are
        # unsigned up to 2**64.  Their 128-bit product P is reduced with
        # 2**65 == -1 (mod M): P=r+h*2**65 (r<2**65), so P mod M == r-h.
        # The single exceptional unsigned product is 2**64*2**64=2**128;
        # its magnitude residue is M-2**63, i.e. canonical -2**63.
        a.label("rt_loint_mul")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(64)
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        a.mov_mi32(RBP, -8, 0)
        a.test_rr(R9, R9)
        a.jcc("ns", "rt_lmul.amag")
        a.mov_mi32(RBP, -8, 1)
        neg128(R8, R9)
        a.label("rt_lmul.amag")
        a.mov_mr(RBP, -24, R8)
        a.mov_mr(RBP, -32, R9)
        a.mov_rm(R8, RDX, 0)
        a.mov_rm(R9, RDX, 8)
        a.mov_mi32(RBP, -16, 0)
        a.test_rr(R9, R9)
        a.jcc("ns", "rt_lmul.bmag")
        a.mov_mi32(RBP, -16, 1)
        neg128(R8, R9)
        a.label("rt_lmul.bmag")
        a.mov_mr(RBP, -40, R8)
        a.mov_mr(RBP, -48, R9)
        # Any non-zero high word means that magnitude is exactly 2**64.
        a.mov_rm(R10, RBP, -32)
        a.mov_rm(R11, RBP, -48)
        a.test_rr(R10, R10)
        a.jcc("ne", "rt_lmul.a_big")
        a.test_rr(R11, R11)
        a.jcc("ne", "rt_lmul.b_big")
        a.mov_rm(RAX, RBP, -24)
        a.mov_rm(R11, RBP, -40)
        a.mul_r(R11)                   # product of two magnitudes < 2**64
        a.jmp("rt_lmul.reduce")
        a.label("rt_lmul.a_big")
        a.test_rr(R11, R11)
        a.jcc("ne", "rt_lmul.both_big")
        # 2**64 * B_low = (B_low << 64), an exact unsigned 128-bit product.
        a.xor_rr(RAX, RAX)
        a.mov_rm(RDX, RBP, -40)
        a.jmp("rt_lmul.reduce")
        a.label("rt_lmul.b_big")
        # A_big && B_big was handled first; here only B is exactly 2**64.
        a.xor_rr(RAX, RAX)
        a.mov_rm(RDX, RBP, -24)
        a.jmp("rt_lmul.reduce")
        a.label("rt_lmul.both_big")
        # P=2**128 has a 129th bit, so set its residue explicitly:
        # (2**65+1)-2**63 = 0x1_8000000000000001 in base 2**64.
        a.mov_ri(RAX, 0x8000000000000001)
        a.mov_ri32(R10, 1)
        a.jmp("rt_lmul.check_high")

        a.label("rt_lmul.reduce")
        # RDX:RAX is the unsigned 128-bit product P.  r is its low 65 bits
        # (RDX bit 0 becomes bit 64), h is P>>65 (RDX>>1).
        a.mov_rr(R10, RDX)
        a.mov_rr(R11, RDX)
        a.mov_ri32(R8, 1)
        a.and_rr(R10, R8)
        a.shr_imm(R11, 1)
        a.sub_rr(RAX, R11)             # low word of r-h
        a.mov_ri32(R8, 0)              # MOV preserves the borrow flag
        a.sbb_rr(R10, R8)              # signed high word: -1, 0 or +1
        a.test_rr(R10, R10)
        a.jcc("ns", "rt_lmul.check_high")
        # Negative t=r-h: add M=(2,1) in base 2**64.
        a.mov_ri32(R8, 1)
        a.add_rr(RAX, R8)
        a.mov_ri32(R8, 2)
        a.adc_rr(R10, R8)
        a.label("rt_lmul.check_high")
        # Magnitude residue is in [0, 2**65].  Residues above L=2**64
        # represent negative canonical values; subtract M when high==1
        # and low is non-zero.
        a.mov_ri32(R8, 1)
        a.cmp_rr(R10, R8)
        a.jcc("l", "rt_lmul.canonical")
        a.jcc("g", "rt_lmul.subtract_modulus")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_lmul.canonical")
        a.label("rt_lmul.subtract_modulus")
        a.mov_ri32(R8, 1)
        a.sub_rr(RAX, R8)
        a.mov_ri32(R8, 2)
        a.sbb_rr(R10, R8)
        a.label("rt_lmul.canonical")
        a.mov_rr(R8, RAX)
        a.mov_rr(R9, R10)
        a.mov_rm(R10, RBP, -8)
        a.mov_rm(R11, RBP, -16)
        a.xor_rr(R10, R11)
        a.test_rr(R10, R10)
        a.jcc("e", "rt_lmul.signok")
        neg128(R8, R9)
        a.label("rt_lmul.signok")
        store_boxed_result("rt_lmul.alloc_failed")

        # rt_loint_cmp: signed 128-bit comparison -> RAX in {-1, 0, +1}.
        a.label("rt_loint_cmp")
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        a.mov_rm(R10, RDX, 0)
        a.mov_rm(R11, RDX, 8)
        a.cmp_rr(R9, R11)
        a.jcc("g", "rt_lcmp.greater")
        a.jcc("l", "rt_lcmp.less")
        a.cmp_rr(R8, R10)
        a.jcc("a", "rt_lcmp.greater")
        a.jcc("b", "rt_lcmp.less")
        a.xor_rr(RAX, RAX)
        a.ret()
        a.label("rt_lcmp.greater")
        a.mov_ri32(RAX, 1)
        a.ret()
        a.label("rt_lcmp.less")
        a.mov_ri(RAX, -1)
        a.ret()

        # rt_loint_div / rt_loint_mod: shared signed magnitude division.
        # Inputs RCX and RDX are boxes. Returns quotient box in RAX and
        # remainder box in RDX (truncation toward zero, remainder sign = lhs).
        for entry, msg in (("rt_loint_div", "rt.err.loint.div0"),
                           ("rt_loint_mod", "rt.err.loint.mod0")):
            a.label(entry)
            a.lea_rip(R11, msg)
            a.jmp("rt_loint_divmod")
        a.label("rt_loint_divmod")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(160)
        a.mov_mr(RBP, -136, R11)
        a.mov_rm(R8, RCX, 0)
        a.mov_mr(RBP, -8, R8)
        a.mov_rm(R8, RCX, 8)
        a.mov_mr(RBP, -16, R8)
        a.mov_rm(R8, RDX, 0)
        a.mov_mr(RBP, -24, R8)
        a.mov_rm(R8, RDX, 8)
        a.mov_mr(RBP, -32, R8)
        # Divisor zero check.
        a.mov_rm(R8, RBP, -24)
        a.mov_rm(R9, RBP, -32)
        a.mov_rr(R10, R8)
        a.or_rr(R10, R9)
        a.test_rr(R10, R10)
        a.jcc("e", "rt_ldm.zero")
        # Absolute value of lhs.
        a.mov_rm(R8, RBP, -8)
        a.mov_rm(R9, RBP, -16)
        a.mov_mi32(RBP, -40, 0)
        a.test_rr(R9, R9)
        a.jcc("ns", "rt_ldm.amag")
        a.mov_mi32(RBP, -40, 1)
        neg128(R8, R9)
        a.label("rt_ldm.amag")
        a.mov_mr(RBP, -56, R8)
        a.mov_mr(RBP, -64, R9)
        # Absolute value of rhs.
        a.mov_rm(R8, RBP, -24)
        a.mov_rm(R9, RBP, -32)
        a.mov_mi32(RBP, -48, 0)
        a.test_rr(R9, R9)
        a.jcc("ns", "rt_ldm.bmag")
        a.mov_mi32(RBP, -48, 1)
        neg128(R8, R9)
        a.label("rt_ldm.bmag")
        a.mov_mr(RBP, -72, R8)
        a.mov_mr(RBP, -80, R9)
        a.mov_rm(R11, RBP, -80)
        a.test_rr(R11, R11)
        a.jcc("ne", "rt_ldm.bpow")
        a.mov_rm(R10, RBP, -72)
        a.mov_rm(R9, RBP, -64)
        a.test_rr(R9, R9)
        a.jcc("ne", "rt_ldm.apow")
        # Both magnitudes fit in 64 bits.
        a.mov_rm(RAX, RBP, -56)
        a.xor_rr(RDX, RDX)
        a.div_r(R10)
        a.mov_mr(RBP, -88, RAX)
        a.mov_mi32(RBP, -96, 0)
        a.mov_mr(RBP, -104, RDX)
        a.mov_mi32(RBP, -112, 0)
        a.jmp("rt_ldm.adjust")
        a.label("rt_ldm.apow")
        # lhs magnitude is 2**64; rhs is a non-zero u64.
        a.mov_rm(R10, RBP, -72)
        a.mov_ri32(R11, 1)
        a.cmp_rr(R10, R11)
        a.jcc("ne", "rt_ldm.apow.general")
        # 2**64 / 1 = 2**64.
        a.xor_rr(RAX, RAX)
        a.mov_ri32(RDX, 1)
        a.mov_mr(RBP, -88, RAX)
        a.mov_mr(RBP, -96, RDX)
        a.mov_mi32(RBP, -104, 0)
        a.mov_mi32(RBP, -112, 0)
        a.jmp("rt_ldm.adjust")
        a.label("rt_ldm.apow.general")
        a.mov_ri32(RDX, 1)
        a.xor_rr(RAX, RAX)
        a.div_r(R10)
        a.mov_mr(RBP, -88, RAX)
        a.mov_mi32(RBP, -96, 0)
        a.mov_mr(RBP, -104, RDX)
        a.mov_mi32(RBP, -112, 0)
        a.jmp("rt_ldm.adjust")
        a.label("rt_ldm.bpow")
        # rhs magnitude is 2**64; lhs is at most 2**64.
        a.mov_rm(R9, RBP, -64)
        a.test_rr(R9, R9)
        a.jcc("e", "rt_ldm.bpow.small")
        a.mov_mi32(RBP, -88, 1)
        a.mov_mi32(RBP, -96, 0)
        a.mov_mi32(RBP, -104, 0)
        a.mov_mi32(RBP, -112, 0)
        a.jmp("rt_ldm.adjust")
        a.label("rt_ldm.bpow.small")
        a.mov_mi32(RBP, -88, 0)
        a.mov_mi32(RBP, -96, 0)
        a.mov_rm(R8, RBP, -56)
        a.mov_mr(RBP, -104, R8)
        a.mov_mi32(RBP, -112, 0)
        a.label("rt_ldm.adjust")
        # Quotient sign = sign(lhs) XOR sign(rhs).
        a.mov_rm(R10, RBP, -40)
        a.mov_rm(R11, RBP, -48)
        a.xor_rr(R10, R11)
        a.test_rr(R10, R10)
        a.jcc("e", "rt_ldm.qsign")
        a.mov_rm(R8, RBP, -88)
        a.mov_rm(R9, RBP, -96)
        neg128(R8, R9)
        a.mov_mr(RBP, -88, R8)
        a.mov_mr(RBP, -96, R9)
        a.label("rt_ldm.qsign")
        # Remainder takes the sign of lhs (C/C++ and X truncation).
        a.mov_rm(R10, RBP, -40)
        a.test_rr(R10, R10)
        a.jcc("e", "rt_ldm.rsign")
        a.mov_rm(R8, RBP, -104)
        a.mov_rm(R9, RBP, -112)
        neg128(R8, R9)
        a.mov_mr(RBP, -104, R8)
        a.mov_mr(RBP, -112, R9)
        a.label("rt_ldm.rsign")
        a.mov_ri32(RCX, 16)
        a.call("rt_alloc")
        a.mov_mr(RBP, -120, RAX)
        a.mov_ri32(RCX, 16)
        a.call("rt_alloc")
        a.mov_mr(RBP, -128, RAX)
        a.mov_rm(R8, RBP, -120)
        a.mov_rm(R10, RBP, -88)
        a.mov_mr(R8, 0, R10)
        a.mov_rm(R10, RBP, -96)
        a.mov_mr(R8, 8, R10)
        a.mov_rm(R8, RBP, -128)
        a.mov_rm(R10, RBP, -104)
        a.mov_mr(R8, 0, R10)
        a.mov_rm(R10, RBP, -112)
        a.mov_mr(R8, 8, R10)
        a.mov_rm(RAX, RBP, -120)
        a.mov_rm(RDX, RBP, -128)
        a.leave()
        a.ret()
        a.label("rt_ldm.zero")
        a.mov_rm(RCX, RBP, -136)
        a.leave()
        a.jmp("rt_die")

        # rt_loint_to_str: signed 128-bit value box -> decimal string header.
        # Repeated 128/64 division by ten; the quotient always fits 64 bits
        # after the first step for the closed ±2**64 range.
        a.label("rt_loint_to_str")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(80)
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        a.mov_mi32(RBP, -8, 0)
        a.test_rr(R9, R9)
        a.jcc("ns", "rt_ltos.mag")
        a.mov_mi32(RBP, -8, 1)
        neg128(R8, R9)
        a.label("rt_ltos.mag")
        a.mov_mr(RBP, -16, R8)
        a.mov_mr(RBP, -24, R9)
        a.mov_ri32(RCX, 64)
        a.call("rt_alloc")
        a.mov_rr(R8, RAX)
        a.lea(R9, R8, 63)
        a.label("rt_ltos.digit")
        a.mov_rm(RAX, RBP, -16)
        a.mov_rm(RDX, RBP, -24)
        a.mov_ri32(RCX, 10)
        a.div_r(RCX)
        a.mov_mr(RBP, -16, RAX)
        a.mov_mi32(RBP, -24, 0)
        a.emit(0x80, 0xC2, 0x30)       # add dl, '0'
        a.mov_mr8(R9, 0, RDX)
        a.dec_r(R9)
        a.test_rr(RAX, RAX)
        a.jcc("ne", "rt_ltos.digit")
        a.lea(R10, R8, 63)
        a.sub_rr(R10, R9)
        a.mov_rm(R11, RBP, -8)
        a.test_rr(R11, R11)
        a.jcc("e", "rt_ltos.nosign")
        a.mov_ri32(RAX, ord("-"))
        a.mov_mr8(R9, 0, RAX)
        a.dec_r(R9)
        a.inc_r(R10)
        a.label("rt_ltos.nosign")
        a.mov_mr(R8, 0, R10)
        a.inc_r(R9)
        a.lea(R11, R8, 8)
        a.mov_rr(RCX, R10)
        a.label("rt_ltos.copy")
        a.mov_rm8(RAX, R9, 0)
        a.mov_mr8(R11, 0, RAX)
        a.inc_r(R9)
        a.inc_r(R11)
        a.dec_r(RCX)
        a.jcc("ne", "rt_ltos.copy")
        a.xor_rr(RAX, RAX)
        a.mov_mr8(R11, 0, RAX)
        a.mov_rr(RAX, R8)
        a.leave()
        a.ret()

        # -- SSE2 floating-point runtime (binary32 / binary64) ------------
        # rt_loint_to_fdouble: RCX=loint box, RDX=error header -> RAX=f64 bits.
        # Only used by explicit integer-to-float conversion, where the closed
        # target range is ±2**32.  The caller selects the target's error text.
        a.label("rt_loint_to_fdouble")
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        a.test_rr(R9, R9)
        a.jcc("ne", "rt_ltf.negative")
        a.mov_ri(R10, INT_MAX)
        a.cmp_rr(R8, R10)
        a.jcc("a", "rt_ltf.fail")
        a.jmp("rt_ltf.ok")
        a.label("rt_ltf.negative")
        a.mov_ri(R10, -1)
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_ltf.fail")
        a.mov_ri(R10, INT_MIN)
        a.cmp_rr(R8, R10)
        a.jcc("b", "rt_ltf.fail")
        a.label("rt_ltf.ok")
        self._sse_cvtsi2sd(0, R8)
        self._sse_movq_gpr_xmm(RAX, 0)
        a.ret()
        a.label("rt_ltf.fail")
        a.mov_rr(RCX, RDX)
        a.jmp("rt_die")

        # rt_f64_to_loint: RCX=signed binary64 bits -> RAX=boxed checked int128.
        # Truncation is toward zero.  The closed ±2**64 range includes values
        # outside signed64, so the large-magnitude branch builds the 128-bit
        # representation from the exact binary64 bits without signed overflow.
        a.label("rt_f64_to_loint")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(48)
        a.mov_mr(RBP, -8, RCX)
        a.mov_rr(RAX, RCX)
        a.mov_ri(R11, 0x7FFFFFFFFFFFFFFF)
        a.and_rr(RAX, R11)
        a.mov_ri(R11, 0x43F0000000000000)       # |value| == 2**64
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_f2l.fail")
        a.mov_ri(R11, 0x43E0000000000000)       # |value| == 2**63
        a.cmp_rr(RAX, R11)
        a.jcc("ae", "rt_f2l.large")
        self._sse_movq_xmm_gpr(0, RCX)
        self._sse_cvttsd2si(RAX, 0)
        a.mov_rr(RDX, RAX)
        a.sar_imm(RDX, 63)
        a.test_rr(RDX, RDX)
        a.jcc("ns", "rt_f2l.small.positive")
        neg128(RAX, RDX)
        a.label("rt_f2l.small.positive")
        a.jmp("rt_f2l.sign")
        a.label("rt_f2l.large")
        a.mov_ri(R11, 0x43F0000000000000)
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_f2l.maxmag")
        self._sse_movq_xmm_gpr(0, RAX)
        a.mov_ri(R11, struct.unpack("<Q", struct.pack("<d", 0.25))[0])
        self._sse_movq_xmm_gpr(1, R11)
        self._sse_op("mulsd", 0, 1)
        self._sse_cvttsd2si(RAX, 0)
        a.shl_imm(RAX, 2)
        a.xor_rr(RDX, RDX)
        a.jmp("rt_f2l.sign")
        a.label("rt_f2l.maxmag")
        a.xor_rr(RAX, RAX)
        a.mov_ri32(RDX, 1)
        a.label("rt_f2l.sign")
        a.mov_mr(RBP, -16, RAX)
        a.mov_mr(RBP, -24, RDX)
        a.mov_rm(RAX, RBP, -8)
        a.test_rr(RAX, RAX)
        a.jcc("ns", "rt_f2l.positive")
        a.mov_rm(R8, RBP, -16)
        a.mov_rm(R9, RBP, -24)
        neg128(R8, R9)
        a.mov_mr(RBP, -16, R8)
        a.mov_mr(RBP, -24, R9)
        a.label("rt_f2l.positive")
        a.mov_ri32(RCX, 16)
        a.call("rt_alloc")
        a.mov_rm(R10, RBP, -16)
        a.mov_mr(RAX, 0, R10)
        a.mov_rm(R10, RBP, -24)
        a.mov_mr(RAX, 8, R10)
        a.leave()
        a.ret()
        a.label("rt_f2l.fail")
        a.lea_rip(RCX, "rt.err.loint.conv")
        a.leave()
        a.jmp("rt_die")

        # rt_loint_to_double: RCX=boxed signed128 -> RAX=nearest binary64 bits.
        # Used only to compare a loint with a floating value.  Small values
        # use CVTSI2SD directly; magnitudes in [2**63, 2**64) are converted
        # via an exact quarter then restored, avoiding unsigned narrowing.
        a.label("rt_loint_to_double")
        a.mov_rm(R8, RCX, 0)
        a.mov_rm(R9, RCX, 8)
        a.xor_rr(R10, R10)
        a.test_rr(R9, R9)
        a.jcc("ns", "rt_l2d.positive")
        a.mov_ri32(R10, 1)
        neg128(R8, R9)
        a.label("rt_l2d.positive")
        a.test_rr(R9, R9)
        a.jcc("ne", "rt_l2d.maxmag")
        a.test_rr(R8, R8)
        a.jcc("s", "rt_l2d.big")
        self._sse_cvtsi2sd(0, R8)
        self._sse_movq_gpr_xmm(RAX, 0)
        a.jmp("rt_l2d.sign")
        a.label("rt_l2d.big")
        a.mov_rr(RAX, R8)
        a.shr_imm(RAX, 2)
        self._sse_cvtsi2sd(0, RAX)
        a.mov_ri(R11, struct.unpack("<Q", struct.pack("<d", 4.0))[0])
        self._sse_movq_xmm_gpr(1, R11)
        self._sse_op("mulsd", 0, 1)
        self._sse_movq_gpr_xmm(RAX, 0)
        a.jmp("rt_l2d.sign")
        a.label("rt_l2d.maxmag")
        a.mov_ri(RAX, 0x43F0000000000000)
        a.label("rt_l2d.sign")
        a.test_rr(R10, R10)
        a.jcc("e", "rt_l2d.done")
        a.mov_ri(R11, 0x8000000000000000)
        a.xor_rr(RAX, R11)
        a.label("rt_l2d.done")
        a.ret()

        # rt_float_to_str: RCX=signed binary64 bits -> RAX=new str header.
        # The reference cpp formatter scales |value| by 100 in an x87
        # long-double (a 64-bit significand) and rounds when the fraction is
        # strictly greater than 0.5.  A binary64 * 100 is exact in that
        # precision, so recover the same integer quotient/remainder with the
        # integer significand M instead of a rounded SSE multiply:
        #   |bits| = M*2**(E-1075)  =>  cents numerator = 25*M, 2**(1073-E)
        # Here E is the biased binary64 exponent and 1010 <= E <= 1055 for
        # the language's closed range; smaller magnitudes round to 0.00.
        a.label("rt_float_to_str")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(80)
        a.mov_mr(RBP, -8, RCX)
        a.mov_rr(RAX, RCX)
        a.mov_ri(RDX, 0x7FFFFFFFFFFFFFFF)
        a.and_rr(RAX, RDX)
        a.mov_rr(R8, RAX)
        a.shr_imm(R8, 52)                         # E
        a.mov_ri(R10, 1010)
        a.cmp_rr(R8, R10)
        a.jcc("b", "rt_fts.tiny")
        a.mov_ri(R10, 0x000FFFFFFFFFFFFF)
        a.and_rr(RAX, R10)                        # fraction
        a.mov_ri(R10, 1 << 52)
        a.or_rr(RAX, R10)                         # M = implicit one + fraction
        a.mov_rr(R11, RAX)
        a.shl_imm(R11, 4)                         # 16*M
        a.mov_rr(R9, RAX)
        a.shl_imm(R9, 3)                          # 8*M
        a.add_rr(RAX, R11)
        a.add_rr(RAX, R9)                         # RAX = 25*M
        a.mov_ri(R10, 1073)
        a.sub_rr(R10, R8)                         # k = 1073-E, 18..63
        a.mov_rr(RCX, R10)
        a.mov_rr(R11, RAX)
        a.shr_cl(R11)                             # floor(cents)
        a.mov_rr(R9, R11)
        a.shl_cl(R9)
        a.sub_rr(RAX, R9)                         # exact remainder
        a.mov_ri(R9, 1)
        a.dec_r(RCX)                              # k-1 (k is at least 18)
        a.shl_cl(R9)                              # half of the divisor
        a.cmp_rr(RAX, R9)
        a.jcc("be", "rt_fts.no_round")            # ties round down
        a.inc_r(R11)
        a.label("rt_fts.no_round")
        a.mov_mr(RBP, -16, R11)                   # non-negative cents
        a.jmp("rt_fts.cents_ready")
        a.label("rt_fts.tiny")
        a.xor_rr(R11, R11)
        a.mov_mr(RBP, -16, R11)
        a.label("rt_fts.cents_ready")
        a.mov_rr(RCX, R11)
        a.call("rt_int_to_str")
        a.mov_mr(RBP, -24, RAX)                  # temporary decimal header
        a.mov_rm(RCX, RAX, 0)
        a.mov_mr(RBP, -32, RCX)                  # digit count d
        a.mov_rm(RDX, RBP, -32)
        a.mov_ri32(R10, 3)
        a.cmp_rr(RDX, R10)
        a.jcc("ae", "rt_fts.padded")
        a.mov_ri32(RDX, 3)
        a.label("rt_fts.padded")
        a.mov_mr(RBP, -40, RDX)                  # padded digit count p >= 3
        a.mov_rm(RAX, RBP, -8)
        a.shr_imm(RAX, 63)
        a.mov_rm(RCX, RBP, -16)
        a.test_rr(RCX, RCX)
        a.jcc("ne", "rt_fts.sign_ready")
        a.xor_rr(RAX, RAX)
        a.label("rt_fts.sign_ready")
        a.mov_mr(RBP, -48, RAX)                  # sign byte count 0 or 1
        a.mov_rm(RCX, RBP, -40)
        a.inc_r(RCX)
        a.add_rr(RCX, RAX)
        a.mov_mr(RBP, -56, RCX)                  # output byte length
        a.lea(RCX, RCX, 9)                       # header + trailing NUL space
        a.call("rt_alloc")
        a.mov_mr(RBP, -64, RAX)
        a.mov_rm(RCX, RBP, -56)
        a.mov_mr(RAX, 0, RCX)
        a.lea(R9, RAX, 8)
        a.mov_rm(RCX, RBP, -48)
        a.test_rr(RCX, RCX)
        a.jcc("e", "rt_fts.nosign")
        a.mov_al_imm(ord("-"))
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R9)
        a.label("rt_fts.nosign")
        a.mov_mr(RBP, -72, R9)                   # destination cursor
        a.mov_rm(R10, RBP, -24)
        a.lea(R10, R10, 8)                       # source digits
        a.mov_rm(R11, RBP, -40)                  # p
        a.lea(RCX, R11, -2)                      # decimal point position
        a.mov_rm(RDX, RBP, -40)
        a.mov_rm(RAX, RBP, -32)
        a.sub_rr(RDX, RAX)                       # zero padding count z = p-d
        a.xor_rr(R8, R8)                         # j = 0
        a.label("rt_fts.loop")
        a.cmp_rr(R8, R11)
        a.jcc("ae", "rt_fts.done")
        a.mov_rr(RAX, R8)
        a.cmp_rr(RAX, RCX)
        a.jcc("ne", "rt_fts.nodot")
        a.mov_ri32(RAX, ord("."))
        a.mov_rm(R9, RBP, -72)
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R9)
        a.mov_mr(RBP, -72, R9)
        a.label("rt_fts.nodot")
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_fts.real")
        a.mov_ri32(RAX, ord("0"))
        a.mov_rm(R9, RBP, -72)
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R9)
        a.mov_mr(RBP, -72, R9)
        a.jmp("rt_fts.next")
        a.label("rt_fts.real")
        a.mov_rm8(RAX, R10, 0)
        a.mov_rm(R9, RBP, -72)
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R10)
        a.inc_r(R9)
        a.mov_mr(RBP, -72, R9)
        a.label("rt_fts.next")
        a.inc_r(R8)
        a.jmp("rt_fts.loop")
        a.label("rt_fts.done")
        a.mov_rm(RAX, RBP, -64)
        a.leave()
        a.ret()

        # -- native List runtime -----------------------------------------
        # A List value is a pointer to {len, capacity, data}.  Elements are
        # 16-byte tagged pairs; the payload of a str is its immutable header
        # address and the payload of a list is another descriptor address.
        # All allocations are immutable-address arena chunks.  Growth copies
        # the element array and leaves the descriptor address stable.
        self._add_string("rt.list.open", "[")
        self._add_string("rt.list.close", "]")
        self._add_string("rt.list.comma", ", ")

        a.label("rt_list_new")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(32)
        a.mov_ri32(RCX, 24)
        a.call("rt_alloc")
        a.leave()
        a.ret()

        a.label("rt_list_append")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(80)
        a.mov_mr(RBP, -8, RCX)          # descriptor
        a.mov_mr(RBP, -16, RDX)         # incoming pair
        a.mov_rm(RAX, RCX, 0)
        a.mov_rm(RDX, RCX, 8)
        a.cmp_rr(RAX, RDX)
        a.jcc("b", "rt_la.store")
        # Grow: new cap = max(4, cap*2).
        a.test_rr(RDX, RDX)
        a.jcc("ne", "rt_la.double")
        a.mov_ri32(RDX, 4)
        a.jmp("rt_la.havecap")
        a.label("rt_la.double")
        a.add_rr(RDX, RDX)
        a.label("rt_la.havecap")
        a.mov_mr(RBP, -24, RDX)
        a.mov_rr(RCX, RDX)
        a.shl_imm(RCX, 4)
        a.call("rt_alloc")
        a.mov_mr(RBP, -32, RAX)
        # Copy the current elements to the fresh, zeroed array.
        a.xor_rr(R8, R8)
        a.label("rt_la.copy_check")
        a.mov_rm(R9, RBP, -8)
        a.mov_rm(R9, R9, 0)
        a.cmp_rr(R8, R9)
        a.jcc("ae", "rt_la.copy_done")
        a.mov_rr(R10, R8)
        a.shl_imm(R10, 4)
        a.mov_rm(R11, RBP, -8)
        a.mov_rm(R11, R11, 16)
        a.add_rr(R11, R10)
        a.mov_rm(RAX, R11, 0)
        a.mov_rm(RDX, R11, 8)
        a.mov_rm(R11, RBP, -32)
        a.add_rr(R11, R10)
        a.mov_mr(R11, 0, RAX)
        a.mov_mr(R11, 8, RDX)
        a.inc_r(R8)
        a.jmp("rt_la.copy_check")
        a.label("rt_la.copy_done")
        a.mov_rm(RAX, RBP, -8)
        a.mov_rm(RDX, RBP, -32)
        a.mov_mr(RAX, 16, RDX)
        a.mov_rm(RDX, RBP, -24)
        a.mov_mr(RAX, 8, RDX)
        a.label("rt_la.store")
        a.mov_rm(R9, RBP, -8)
        a.mov_rm(R10, R9, 0)
        a.mov_rr(R11, R10)
        a.shl_imm(R11, 4)
        a.mov_rm(RDX, R9, 16)
        a.add_rr(RDX, R11)
        a.mov_rm(R11, RBP, -16)
        a.mov_rm(RAX, R11, 0)
        a.mov_mr(RDX, 0, RAX)
        a.mov_rm(RAX, R11, 8)
        a.mov_mr(RDX, 8, RAX)
        a.inc_r(R10)
        a.mov_mr(R9, 0, R10)
        a.mov_rr(RAX, R9)
        a.leave()
        a.ret()

        a.label("rt_list_get")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(48)
        a.mov_mr(RBP, -8, RCX)
        a.mov_mr(RBP, -16, RDX)
        a.mov_rm(RAX, RCX, 0)
        a.test_rr(RDX, RDX)
        a.jcc("ns", "rt_lg.nonneg")
        a.add_rr(RDX, RAX)
        a.label("rt_lg.nonneg")
        a.test_rr(RDX, RDX)
        a.jcc("s", "rt_lg.bad")
        a.cmp_rr(RDX, RAX)
        a.jcc("ae", "rt_lg.bad")
        a.mov_rr(R10, RDX)
        a.shl_imm(R10, 4)
        a.mov_rm(R11, RCX, 16)
        a.add_rr(R11, R10)
        a.mov_mr(RBP, -24, R11)
        a.mov_ri32(RCX, 16)
        a.call("rt_alloc")
        a.mov_rm(R11, RBP, -24)
        a.mov_rm(RDX, R11, 0)
        a.mov_mr(RAX, 0, RDX)
        a.mov_rm(RDX, R11, 8)
        a.mov_mr(RAX, 8, RDX)
        a.leave()
        a.ret()
        a.label("rt_lg.bad")
        a.leave()
        a.lea_rip(RCX, "rt.err.list.index")
        a.jmp("rt_die")

        # RCX = descriptor, RDX = signed index, R8 = address of replacement pair.
        a.label("rt_list_set")
        a.mov_rm(RAX, RCX, 0)
        a.test_rr(RDX, RDX)
        a.jcc("ns", "rt_ls.nonneg")
        a.add_rr(RDX, RAX)
        a.label("rt_ls.nonneg")
        a.test_rr(RDX, RDX)
        a.jcc("s", "rt_ls.bad")
        a.cmp_rr(RDX, RAX)
        a.jcc("ae", "rt_ls.bad")
        a.mov_rr(R10, RDX)
        a.shl_imm(R10, 4)
        a.mov_rm(R11, RCX, 16)
        a.add_rr(R11, R10)
        a.mov_rm(RAX, R8, 0)
        a.mov_mr(R11, 0, RAX)
        a.mov_rm(RAX, R8, 8)
        a.mov_mr(R11, 8, RAX)
        a.ret()
        a.label("rt_ls.bad")
        a.lea_rip(RCX, "rt.err.list.index")
        a.jmp("rt_die")

        # Quote one immutable str for display inside a list.  The result is a
        # fresh header whose contents escape quote, backslash and LF/CR/TAB.
        a.label("rt_str_quote")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(64)
        a.mov_mr(RBP, -8, RCX)
        a.mov_rm(RAX, RCX, 0)
        a.mov_mr(RBP, -16, RAX)
        a.mov_rr(RCX, RAX)
        a.add_rr(RCX, RCX)
        a.mov_ri32(RDX, 10)
        a.add_rr(RCX, RDX)
        a.call("rt_alloc")
        a.mov_mr(RBP, -24, RAX)
        a.lea(R9, RAX, 8)
        a.mov_ri32(RAX, 34)
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R9)
        a.mov_rm(R8, RBP, -8)
        a.lea(R8, R8, 8)
        a.mov_rm(R10, RBP, -16)
        a.add_rr(R10, R8)
        a.label("rt_sq.loop")
        a.cmp_rr(R8, R10)
        a.jcc("ae", "rt_sq.done")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(RDX, 34)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_sq.dquote")
        a.mov_ri32(RDX, 92)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_sq.slash")
        a.mov_ri32(RDX, 10)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_sq.nl")
        a.mov_ri32(RDX, 13)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_sq.cr")
        a.mov_ri32(RDX, 9)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_sq.tab")
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R9)
        a.jmp("rt_sq.next")
        a.label("rt_sq.dquote")
        a.mov_ri32(RDX, 34)
        a.jmp("rt_sq.escape")
        a.label("rt_sq.slash")
        a.mov_ri32(RDX, 92)
        a.jmp("rt_sq.escape")
        a.label("rt_sq.nl")
        a.mov_ri32(RDX, 110)
        a.jmp("rt_sq.escape")
        a.label("rt_sq.cr")
        a.mov_ri32(RDX, 114)
        a.jmp("rt_sq.escape")
        a.label("rt_sq.tab")
        a.mov_ri32(RDX, 116)
        a.label("rt_sq.escape")
        a.mov_ri32(RAX, 92)
        a.mov_mr8(R9, 0, RAX)
        a.mov_mr8(R9, 1, RDX)
        a.lea(R9, R9, 2)
        a.label("rt_sq.next")
        a.inc_r(R8)
        a.jmp("rt_sq.loop")
        a.label("rt_sq.done")
        a.mov_ri32(RAX, 34)
        a.mov_mr8(R9, 0, RAX)
        a.inc_r(R9)
        a.xor_rr(RAX, RAX)
        a.mov_mr8(R9, 0, RAX)
        a.mov_rm(R11, RBP, -24)
        a.lea(R11, R11, 8)
        a.mov_rr(RAX, R9)
        a.sub_rr(RAX, R11)
        a.mov_rm(RDX, RBP, -24)
        a.mov_mr(RDX, 0, RAX)
        a.mov_rr(RAX, RDX)
        a.leave()
        a.ret()

        # -- native strict JSON syntax validation -----------------------
        # The public entry point is `json.valid(str) -> bool`.  This first
        # general-JSON slice validates RFC 8259 grammar directly in x86-64
        # machine code.  It does not call Python/C libraries and does not build
        # an X-flavoured JSON object model yet.
        #
        # `json.stringify(str) -> str` is the companion string-serialization
        # slice below: it returns one quoted JSON string, with RFC 8259
        # escaping for quote, backslash and every C0 control byte.  Other
        # UTF-8 bytes (including non-ASCII text) are copied unchanged.
        self._add_string("rt.json.hexdigits", "0123456789abcdef")
        a.label("rt_json_stringify")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(64)
        a.mov_mr(RBP, -8, RCX)             # source string header
        a.mov_rm(R8, RCX, 0)               # source byte length
        a.mov_mr(RBP, -16, R8)
        a.lea(R9, RCX, 8)                  # source cursor
        a.mov_rr(R10, R9)
        a.add_rr(R10, R8)                  # source end
        a.mov_ri32(R11, 2)                 # opening + closing quote
        # First pass: compute the exact payload size.  Quote/backslash and the
        # seven short escapes need two bytes; other C0 bytes need \u00xx (6).
        a.label("rt_json_stringify.size_loop")
        a.cmp_rr(R9, R10)
        a.jcc("ae", "rt_json_stringify.size_done")
        a.movzx_r32_rm8(RAX, R9, 0)
        for code in (34, 92, 8, 9, 10, 12, 13):
            a.mov_ri32(RDX, code)
            a.cmp_rr(RAX, RDX)
            a.jcc("e", "rt_json_stringify.size_two")
        a.mov_ri32(RDX, 32)
        a.cmp_rr(RAX, RDX)
        a.jcc("b", "rt_json_stringify.size_six")
        a.inc_r(R11)
        a.jmp("rt_json_stringify.size_next")
        a.label("rt_json_stringify.size_two")
        a.lea(R11, R11, 2)
        a.jmp("rt_json_stringify.size_next")
        a.label("rt_json_stringify.size_six")
        a.lea(R11, R11, 6)
        a.label("rt_json_stringify.size_next")
        a.inc_r(R9)
        a.jmp("rt_json_stringify.size_loop")
        a.label("rt_json_stringify.size_done")
        a.mov_mr(RBP, -24, R11)            # exact payload byte count
        a.mov_ri32(RDX, ARENA_SIZE - 16)   # leave header/NUL and 8-byte rounding
        a.cmp_rr(R11, RDX)
        a.jcc("a", "rt_json_stringify.oom")
        a.lea(RCX, R11, 9)                 # header + payload + trailing NUL
        a.call("rt_alloc")
        a.mov_mr(RBP, -32, RAX)            # result header
        a.lea(R8, RAX, 8)                  # destination cursor
        a.mov_ri32(RAX, 34)
        a.mov_mr8(R8, 0, RAX)
        a.inc_r(R8)
        # Second pass: write exact RFC 8259 string contents.
        a.mov_rm(RCX, RBP, -8)
        a.lea(R9, RCX, 8)
        a.mov_rm(R10, RBP, -16)
        a.add_rr(R10, R9)
        a.label("rt_json_stringify.copy_loop")
        a.cmp_rr(R9, R10)
        a.jcc("ae", "rt_json_stringify.done")
        a.movzx_r32_rm8(RAX, R9, 0)
        for code in (34, 92):
            a.mov_ri32(RDX, code)
            a.cmp_rr(RAX, RDX)
            a.jcc("e", "rt_json_stringify.esc_same")
        a.mov_ri32(RDX, 8)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_json_stringify.esc_b")
        a.mov_ri32(RDX, 12)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_json_stringify.esc_f")
        a.mov_ri32(RDX, 10)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_json_stringify.esc_n")
        a.mov_ri32(RDX, 13)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_json_stringify.esc_r")
        a.mov_ri32(RDX, 9)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_json_stringify.esc_t")
        a.mov_ri32(RDX, 32)
        a.cmp_rr(RAX, RDX)
        a.jcc("b", "rt_json_stringify.esc_u")
        a.mov_mr8(R8, 0, RAX)
        a.inc_r(R8)
        a.jmp("rt_json_stringify.copy_next")
        a.label("rt_json_stringify.esc_same")
        a.mov_ri32(RDX, 92)
        a.mov_mr8(R8, 0, RDX)
        a.mov_mr8(R8, 1, RAX)
        a.lea(R8, R8, 2)
        a.jmp("rt_json_stringify.copy_next")
        a.label("rt_json_stringify.esc_b")
        a.mov_ri32(RDX, 98)                # b
        a.jmp("rt_json_stringify.esc_short")
        a.label("rt_json_stringify.esc_f")
        a.mov_ri32(RDX, 102)               # f
        a.jmp("rt_json_stringify.esc_short")
        a.label("rt_json_stringify.esc_n")
        a.mov_ri32(RDX, 110)               # n
        a.jmp("rt_json_stringify.esc_short")
        a.label("rt_json_stringify.esc_r")
        a.mov_ri32(RDX, 114)               # r
        a.jmp("rt_json_stringify.esc_short")
        a.label("rt_json_stringify.esc_t")
        a.mov_ri32(RDX, 116)               # t
        a.label("rt_json_stringify.esc_short")
        a.mov_ri32(RAX, 92)
        a.mov_mr8(R8, 0, RAX)
        a.mov_mr8(R8, 1, RDX)
        a.lea(R8, R8, 2)
        a.jmp("rt_json_stringify.copy_next")
        a.label("rt_json_stringify.esc_u")
        a.mov_ri32(RDX, 92)
        a.mov_mr8(R8, 0, RDX)
        a.mov_ri32(RDX, 117)               # u
        a.mov_mr8(R8, 1, RDX)
        a.mov_ri32(RDX, 48)                # two leading zero hex digits
        a.mov_mr8(R8, 2, RDX)
        a.mov_mr8(R8, 3, RDX)
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 4)
        a.mov_ri32(R11, 15)
        a.and_rr(RDX, R11)
        a.lea_rip(RCX, "rt.json.hexdigits")
        a.lea(RCX, RCX, 8)
        a.add_rr(RCX, RDX)
        a.movzx_r32_rm8(RAX, RCX, 0)
        a.mov_mr8(R8, 4, RAX)
        a.movzx_r32_rm8(RAX, R9, 0)
        a.mov_rr(RDX, RAX)
        a.mov_ri32(R11, 15)
        a.and_rr(RDX, R11)
        a.lea_rip(RCX, "rt.json.hexdigits")
        a.lea(RCX, RCX, 8)
        a.add_rr(RCX, RDX)
        a.movzx_r32_rm8(RAX, RCX, 0)
        a.mov_mr8(R8, 5, RAX)
        a.lea(R8, R8, 6)
        a.label("rt_json_stringify.copy_next")
        a.inc_r(R9)
        a.jmp("rt_json_stringify.copy_loop")
        a.label("rt_json_stringify.done")
        a.mov_ri32(RAX, 34)
        a.mov_mr8(R8, 0, RAX)
        a.inc_r(R8)
        a.xor_rr(RAX, RAX)
        a.mov_mr8(R8, 0, RAX)            # terminating NUL is outside the length
        a.mov_rm(RDX, RBP, -32)
        a.lea(RCX, RDX, 8)
        a.mov_rr(RAX, R8)
        a.sub_rr(RAX, RCX)
        a.mov_mr(RDX, 0, RAX)             # header stores raw UTF-8 byte length
        a.mov_rr(RAX, RDX)
        a.leave()
        a.ret()
        a.label("rt_json_stringify.oom")
        a.lea_rip(RCX, "rt.err.oom")
        a.call("rt_die")                  # aligned entry; this call never returns

        # -- native JSON string decoder ---------------------------------
        # `json.decode_string(str) -> str` consumes one complete RFC 8259
        # string token surrounded by optional JSON whitespace.  Output is
        # at most the input byte length, so one allocation of len+9 bytes
        # (8-byte str header + payload + trailing NUL) suffices.  Unicode
        # escapes are decoded to UTF-8 scalar values; unpaired surrogates
        # are errors even though json.valid only checks their hex syntax.
        a.label("rt_json_decode_string")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(64)
        a.mov_mr(RBP, -8, RCX)
        a.lea(R8, RCX, 8)                  # source cursor
        a.mov_rm(RAX, RCX, 0)              # source byte length
        a.mov_rr(R9, R8)
        a.add_rr(R9, RAX)                  # source end
        a.mov_mr(RBP, -24, R9)
        # Skip optional whitespace before the single string token.
        a.label("rt_jds.lead")
        a.cmp_rr(R8, R9)
        a.jcc("ae", "rt_jds.fail")
        a.movzx_r32_rm8(RAX, R8, 0)
        for code in (32, 9, 10, 13):
            a.mov_ri32(R11, code)
            a.cmp_rr(RAX, R11)
            a.jcc("e", "rt_jds.lead_next")
        a.mov_ri32(R11, 34)
        a.cmp_rr(RAX, R11)
        a.jcc("ne", "rt_jds.fail")
        a.inc_r(R8)
        a.mov_mr(RBP, -16, R8)             # first content-input byte
        # Allocate the result before decoding; no calls occur in the loop.
        a.mov_rm(RCX, RBP, -8)
        a.mov_rm(RCX, RCX, 0)
        a.mov_ri32(R11, 9)
        a.add_rr(RCX, R11)                 # header + max payload + NUL
        a.call("rt_alloc")
        a.mov_mr(RBP, -32, RAX)
        a.lea(R10, RAX, 8)                 # nonzero payload/result cursor
        a.mov_rm(R8, RBP, -16)
        a.mov_rm(R9, RBP, -24)
        a.jmp("rt_jds.loop")
        a.label("rt_jds.lead_next")
        a.inc_r(R8)
        a.jmp("rt_jds.lead")

        a.label("rt_jds.loop")
        a.cmp_rr(R8, R9)
        a.jcc("ae", "rt_jds.fail")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.inc_r(R8)
        a.mov_ri32(R11, 34)                # closing quote
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.after")
        a.mov_ri32(R11, 92)                # backslash
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.escape")
        a.mov_ri32(R11, 32)
        a.cmp_rr(RAX, R11)
        a.jcc("b", "rt_jds.fail")          # raw control bytes are illegal
        # A normal UTF-8 byte is copied unchanged; str already guarantees
        # that its overall byte sequence is valid UTF-8.
        a.mov_mr8(R10, 0, RAX)
        a.inc_r(R10)
        a.jmp("rt_jds.loop")

        a.label("rt_jds.escape")
        a.cmp_rr(R8, R9)
        a.jcc("ae", "rt_jds.fail")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.inc_r(R8)
        for code in (34, 92, 47):
            a.mov_ri32(R11, code)
            a.cmp_rr(RAX, R11)
            a.jcc("e", "rt_jds.put_one")
        a.mov_ri32(R11, 98)                # b
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.esc_b")
        a.mov_ri32(R11, 102)               # f
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.esc_f")
        a.mov_ri32(R11, 110)               # n
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.esc_n")
        a.mov_ri32(R11, 114)               # r
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.esc_r")
        a.mov_ri32(R11, 116)               # t
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.esc_t")
        a.mov_ri32(R11, 117)               # u
        a.cmp_rr(RAX, R11)
        a.jcc("e", "rt_jds.esc_u")
        a.jmp("rt_jds.fail")
        a.label("rt_jds.esc_b")
        a.mov_ri32(RAX, 8)
        a.jmp("rt_jds.put_one")
        a.label("rt_jds.esc_f")
        a.mov_ri32(RAX, 12)
        a.jmp("rt_jds.put_one")
        a.label("rt_jds.esc_n")
        a.mov_ri32(RAX, 10)
        a.jmp("rt_jds.put_one")
        a.label("rt_jds.esc_r")
        a.mov_ri32(RAX, 13)
        a.jmp("rt_jds.put_one")
        a.label("rt_jds.esc_t")
        a.mov_ri32(RAX, 9)
        a.label("rt_jds.put_one")
        a.mov_mr8(R10, 0, RAX)
        a.inc_r(R10)
        a.jmp("rt_jds.loop")

        a.label("rt_jds.esc_u")
        a.call("rt_json_hex4")             # EAX=code unit, -1 on bad hex
        a.test_rr(RAX, RAX)
        a.jcc("s", "rt_jds.fail")
        a.mov_ri32(R11, 0xD800)
        a.cmp_rr(RAX, R11)
        a.jcc("b", "rt_jds.encode")
        a.mov_ri32(R11, 0xDBFF)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jds.not_high")
        # High surrogate: a second \uXXXX with a low surrogate is required.
        a.mov_mr(RBP, -48, RAX)
        a.mov_rr(RAX, R8)
        a.mov_ri32(R11, 2)
        a.add_rr(RAX, R11)
        a.cmp_rr(RAX, R9)
        a.jcc("a", "rt_jds.fail")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R11, 92)
        a.cmp_rr(RAX, R11)
        a.jcc("ne", "rt_jds.fail")
        a.movzx_r32_rm8(RAX, R8, 1)
        a.mov_ri32(R11, 117)
        a.cmp_rr(RAX, R11)
        a.jcc("ne", "rt_jds.fail")
        a.mov_ri32(R11, 2)
        a.add_rr(R8, R11)
        a.call("rt_json_hex4")
        a.test_rr(RAX, RAX)
        a.jcc("s", "rt_jds.fail")
        a.mov_ri32(R11, 0xDC00)
        a.cmp_rr(RAX, R11)
        a.jcc("b", "rt_jds.fail")
        a.mov_ri32(R11, 0xDFFF)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jds.fail")
        a.mov_rr(RDX, RAX)
        a.mov_ri32(R11, 0xDC00)
        a.sub_rr(RDX, R11)
        a.mov_rm(RCX, RBP, -48)
        a.mov_ri32(R11, 0xD800)
        a.sub_rr(RCX, R11)
        a.shl_imm(RCX, 10)
        a.add_rr(RDX, RCX)
        a.mov_ri32(R11, 0x10000)
        a.add_rr(RDX, R11)
        a.mov_rr(RAX, RDX)
        a.jmp("rt_jds.encode")
        a.label("rt_jds.not_high")
        a.mov_ri32(R11, 0xDFFF)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jds.encode")
        a.jmp("rt_jds.fail")               # standalone low surrogate

        # EAX = Unicode scalar value.  Emit its shortest valid UTF-8.
        a.label("rt_jds.encode")
        a.mov_ri32(R11, 0x7F)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jds.encode2_check")
        a.mov_mr8(R10, 0, RAX)
        a.inc_r(R10)
        a.jmp("rt_jds.loop")
        a.label("rt_jds.encode2_check")
        a.mov_ri32(R11, 0x7FF)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jds.encode3_check")
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 6)
        a.mov_ri32(R11, 0xC0)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 0, RDX)
        a.mov_rr(RDX, RAX)
        a.mov_ri32(R11, 0x3F)
        a.and_rr(RDX, R11)
        a.mov_ri32(R11, 0x80)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 1, RDX)
        a.mov_ri32(R11, 2)
        a.add_rr(R10, R11)
        a.jmp("rt_jds.loop")
        a.label("rt_jds.encode3_check")
        a.mov_ri32(R11, 0xFFFF)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jds.encode4")
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 12)
        a.mov_ri32(R11, 0xE0)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 0, RDX)
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 6)
        a.mov_ri32(R11, 0x3F)
        a.and_rr(RDX, R11)
        a.mov_ri32(R11, 0x80)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 1, RDX)
        a.mov_rr(RDX, RAX)
        a.mov_ri32(R11, 0x3F)
        a.and_rr(RDX, R11)
        a.mov_ri32(R11, 0x80)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 2, RDX)
        a.mov_ri32(R11, 3)
        a.add_rr(R10, R11)
        a.jmp("rt_jds.loop")
        a.label("rt_jds.encode4")
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 18)
        a.mov_ri32(R11, 0xF0)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 0, RDX)
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 12)
        a.mov_ri32(R11, 0x3F)
        a.and_rr(RDX, R11)
        a.mov_ri32(R11, 0x80)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 1, RDX)
        a.mov_rr(RDX, RAX)
        a.shr_imm(RDX, 6)
        a.mov_ri32(R11, 0x3F)
        a.and_rr(RDX, R11)
        a.mov_ri32(R11, 0x80)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 2, RDX)
        a.mov_rr(RDX, RAX)
        a.mov_ri32(R11, 0x3F)
        a.and_rr(RDX, R11)
        a.mov_ri32(R11, 0x80)
        a.or_rr(RDX, R11)
        a.mov_mr8(R10, 3, RDX)
        a.mov_ri32(R11, 4)
        a.add_rr(R10, R11)
        a.jmp("rt_jds.loop")

        # The closing quote is consumed; only RFC whitespace may follow.
        a.label("rt_jds.after")
        a.cmp_rr(R8, R9)
        a.jcc("ae", "rt_jds.done")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.inc_r(R8)
        for code in (32, 9, 10, 13):
            a.mov_ri32(R11, code)
            a.cmp_rr(RAX, R11)
            a.jcc("e", "rt_jds.after")
        a.jmp("rt_jds.fail")

        a.label("rt_jds.done")
        a.xor_rr(RAX, RAX)
        a.mov_mr8(R10, 0, RAX)             # trailing NUL outside byte length
        a.mov_rm(RDX, RBP, -32)
        a.lea(RCX, RDX, 8)
        a.mov_rr(RAX, R10)
        a.sub_rr(RAX, RCX)
        a.mov_mr(RDX, 0, RAX)
        a.mov_rr(RAX, RDX)
        a.leave()
        a.ret()
        a.label("rt_jds.fail")
        a.lea_rip(RCX, "rt.err.json.string")
        a.call("rt_die")                   # never returns

        # R8=cursor, R9=end.  Returns EAX in [0, 0xffff], or RAX=-1 on
        # malformed/missing hex.  Advances R8 only as it consumes bytes.
        a.label("rt_json_hex4")
        a.xor_rr(RDX, RDX)
        a.mov_ri32(RCX, 4)
        a.label("rt_jh4.loop")
        a.cmp_rr(R8, R9)
        a.jcc("ae", "rt_jh4.bad")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.inc_r(R8)
        a.mov_ri32(R11, 48)
        a.cmp_rr(RAX, R11)
        a.jcc("b", "rt_jh4.bad")
        a.mov_ri32(R11, 57)
        a.cmp_rr(RAX, R11)
        a.jcc("be", "rt_jh4.digit")
        a.mov_ri32(R11, 65)
        a.cmp_rr(RAX, R11)
        a.jcc("b", "rt_jh4.bad")
        a.mov_ri32(R11, 70)
        a.cmp_rr(RAX, R11)
        a.jcc("be", "rt_jh4.upper")
        a.mov_ri32(R11, 97)
        a.cmp_rr(RAX, R11)
        a.jcc("b", "rt_jh4.bad")
        a.mov_ri32(R11, 102)
        a.cmp_rr(RAX, R11)
        a.jcc("a", "rt_jh4.bad")
        a.mov_ri32(R11, 87)
        a.sub_rr(RAX, R11)
        a.jmp("rt_jh4.got")
        a.label("rt_jh4.upper")
        a.mov_ri32(R11, 55)
        a.sub_rr(RAX, R11)
        a.jmp("rt_jh4.got")
        a.label("rt_jh4.digit")
        a.mov_ri32(R11, 48)
        a.sub_rr(RAX, R11)
        a.label("rt_jh4.got")
        a.shl_imm(RDX, 4)
        a.or_rr(RDX, RAX)
        a.dec_r(RCX)
        a.jcc("ne", "rt_jh4.loop")
        a.mov_rr(RAX, RDX)
        a.ret()
        a.label("rt_jh4.bad")
        a.mov_ri(RAX, -1)
        a.ret()

        a.label("rt_json_ws")
        a.mov_rr(RAX, RCX)
        a.label("rt_json_ws.loop")
        a.cmp_rr(RAX, RDX)
        a.jcc("ae", "rt_json_ws.done")
        a.movzx_r32_rm8(R8, RAX, 0)
        a.mov_ri32(R9, 32)
        a.cmp_rr(R8, R9)
        a.jcc("e", "rt_json_ws.space")
        a.mov_ri32(R9, 9)
        a.cmp_rr(R8, R9)
        a.jcc("e", "rt_json_ws.space")
        a.mov_ri32(R9, 10)
        a.cmp_rr(R8, R9)
        a.jcc("e", "rt_json_ws.space")
        a.mov_ri32(R9, 13)
        a.cmp_rr(R8, R9)
        a.jcc("ne", "rt_json_ws.done")
        a.label("rt_json_ws.space")
        a.inc_r(RAX)
        a.jmp("rt_json_ws.loop")
        a.label("rt_json_ws.done")
        a.ret()

        a.label("rt_json_valid")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(32)
        a.mov_rm(R8, RCX, 0)              # UTF-8 byte length
        a.lea(R9, RCX, 8)                 # data start
        a.add_rr(R8, R9)                  # data end
        a.mov_mr(RBP, -8, R8)
        a.mov_rr(RCX, R9)
        a.mov_rr(RDX, R8)
        a.call("rt_json_ws")
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.mov_ri32(R8, 0)                  # root depth = 0
        a.call("rt_json_value")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_json_valid.bad")
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.mov_rm(RDX, RBP, -8)
        a.cmp_rr(RAX, RDX)
        a.setcc_al("e")
        a.movzx_eax_al()
        a.leave()
        a.ret()
        a.label("rt_json_valid.bad")
        a.xor_rr(RAX, RAX)
        a.leave()
        a.ret()

        a.label("rt_json_value")
        a.cmp_rr(RCX, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.mov_ri32(RAX, JSON_MAX_DEPTH)
        a.cmp_rr(R8, RAX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(RAX, RCX, 0)
        a.mov_ri32(R9, 123)                # {
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_object")
        a.mov_ri32(R9, 91)                 # [
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_array")
        a.mov_ri32(R9, 34)                 # "
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_string")
        a.mov_ri32(R9, 116)                # t
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_value.true")
        a.mov_ri32(R9, 102)                # f
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_value.false")
        a.mov_ri32(R9, 110)                # n
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_value.null")
        a.mov_ri32(R9, 45)                 # -
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_number")
        a.mov_ri32(R9, 48)                 # 0
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_value.invalid")
        a.mov_ri32(R9, 57)                 # 9
        a.cmp_rr(RAX, R9)
        a.jcc("be", "rt_json_number")
        a.label("rt_json_value.invalid")
        a.xor_rr(RAX, RAX)
        a.ret()

        for literal, label_suffix in (("true", "true"), ("false", "false"), ("null", "null")):
            a.label("rt_json_value." + label_suffix)
            a.lea(R8, RCX, len(literal))
            a.cmp_rr(R8, RDX)
            a.jcc("a", "rt_json_value.invalid")
            for pos, ch in enumerate(literal):
                a.movzx_r32_rm8(R9, RCX, pos)
                a.mov_ri32(R10, ord(ch))
                a.cmp_rr(R9, R10)
                a.jcc("ne", "rt_json_value.invalid")
            a.lea(RAX, RCX, len(literal))
            a.ret()

        # RFC 8259 string: unescaped code points >= U+0020 except quote and
        # backslash; escapes are one of \" \\ \/ \b \f \n \r \t or \uXXXX.
        # The input str is already strict UTF-8, so raw non-ASCII bytes are
        # allowed as UTF-8 data.  Surrogate pairing is deliberately not
        # invented at this syntax-only slice.
        a.label("rt_json_string")
        a.movzx_r32_rm8(R9, RCX, 0)
        a.mov_ri32(R10, 34)
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_json_value.invalid")
        a.lea(R8, RCX, 1)
        a.label("rt_json_string.loop")
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(R9, R8, 0)
        a.inc_r(R8)
        a.mov_ri32(R10, 34)
        a.cmp_rr(R9, R10)
        a.jcc("e", "rt_json_string.ok")
        a.mov_ri32(R10, 92)
        a.cmp_rr(R9, R10)
        a.jcc("e", "rt_json_string.escape")
        a.mov_ri32(R10, 32)
        a.cmp_rr(R9, R10)
        a.jcc("b", "rt_json_value.invalid")
        a.jmp("rt_json_string.loop")
        a.label("rt_json_string.ok")
        a.mov_rr(RAX, R8)
        a.ret()
        a.label("rt_json_string.escape")
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(R9, R8, 0)
        a.inc_r(R8)
        for ch in "\"\\/bfnrt":
            a.mov_ri32(R10, ord(ch))
            a.cmp_rr(R9, R10)
            a.jcc("e", "rt_json_string.loop")
        a.mov_ri32(R10, 117)               # u
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_json_value.invalid")
        a.mov_ri32(R10, 4)
        a.label("rt_json_string.hex")
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(R9, R8, 0)
        a.inc_r(R8)
        for digit_class, (low, high) in enumerate(((48, 57), (65, 70), (97, 102))):
            a.mov_ri32(R11, low)
            a.cmp_rr(R9, R11)
            a.jcc("b", f"rt_json_string.hex_next_{digit_class}")
            a.mov_ri32(R11, high)
            a.cmp_rr(R9, R11)
            a.jcc("be", "rt_json_string.hex_ok")
            a.label(f"rt_json_string.hex_next_{digit_class}")
        a.jmp("rt_json_value.invalid")
        a.label("rt_json_string.hex_ok")
        a.dec_r(R10)
        a.jcc("ne", "rt_json_string.hex")
        a.jmp("rt_json_string.loop")

        # JSON number: -? (0 | [1-9][0-9]*) frac? exp?
        a.label("rt_json_number")
        a.mov_rr(R8, RCX)
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 45)
        a.cmp_rr(RAX, R9)
        a.jcc("ne", "rt_json_number.first")
        a.inc_r(R8)
        a.label("rt_json_number.first")
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 48)
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_number.zero")
        a.mov_ri32(R9, 49)
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_value.invalid")
        a.mov_ri32(R9, 57)
        a.cmp_rr(RAX, R9)
        a.jcc("a", "rt_json_value.invalid")
        a.label("rt_json_number.int_digits")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_number.ok")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 48)
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_number.after_int")
        a.mov_ri32(R9, 57)
        a.cmp_rr(RAX, R9)
        a.jcc("be", "rt_json_number.int_digits")
        a.jmp("rt_json_number.after_int")
        a.label("rt_json_number.zero")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_number.ok")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.label("rt_json_number.after_int")
        a.mov_ri32(R9, 46)                 # .
        a.cmp_rr(RAX, R9)
        a.jcc("ne", "rt_json_number.exp_check")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 48)
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_value.invalid")
        a.mov_ri32(R9, 57)
        a.cmp_rr(RAX, R9)
        a.jcc("a", "rt_json_value.invalid")
        a.label("rt_json_number.frac_digits")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_number.ok")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 48)
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_number.exp_check")
        a.mov_ri32(R9, 57)
        a.cmp_rr(RAX, R9)
        a.jcc("be", "rt_json_number.frac_digits")
        a.label("rt_json_number.exp_check")
        a.mov_ri32(R9, 101)                # e
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_number.exp")
        a.mov_ri32(R9, 69)                 # E
        a.cmp_rr(RAX, R9)
        a.jcc("ne", "rt_json_number.ok")
        a.label("rt_json_number.exp")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 43)                 # +
        a.cmp_rr(RAX, R9)
        a.jcc("e", "rt_json_number.exp_sign")
        a.mov_ri32(R9, 45)                 # -
        a.cmp_rr(RAX, R9)
        a.jcc("ne", "rt_json_number.exp_first")
        a.label("rt_json_number.exp_sign")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_value.invalid")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.label("rt_json_number.exp_first")
        a.mov_ri32(R9, 48)
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_value.invalid")
        a.mov_ri32(R9, 57)
        a.cmp_rr(RAX, R9)
        a.jcc("a", "rt_json_value.invalid")
        a.label("rt_json_number.exp_digits")
        a.inc_r(R8)
        a.cmp_rr(R8, RDX)
        a.jcc("ae", "rt_json_number.ok")
        a.movzx_r32_rm8(RAX, R8, 0)
        a.mov_ri32(R9, 48)
        a.cmp_rr(RAX, R9)
        a.jcc("b", "rt_json_number.ok")
        a.mov_ri32(R9, 57)
        a.cmp_rr(RAX, R9)
        a.jcc("be", "rt_json_number.exp_digits")
        a.label("rt_json_number.ok")
        a.mov_rr(RAX, R8)
        a.ret()

        a.label("rt_json_array")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(48)
        a.mov_mr(RBP, -8, RDX)             # end
        a.mov_mr(RBP, -24, R8)             # container depth
        a.lea(R8, RCX, 1)
        a.mov_rr(RCX, R8)
        a.call("rt_json_ws")
        a.mov_mr(RBP, -16, RAX)            # cursor
        a.mov_rm(R8, RBP, -8)
        a.cmp_rr(RAX, R8)
        a.jcc("ae", "rt_json_array.bad")
        a.movzx_r32_rm8(R9, RAX, 0)
        a.mov_ri32(R10, 93)                # ]
        a.cmp_rr(R9, R10)
        a.jcc("e", "rt_json_array.close_now")
        a.label("rt_json_array.value")
        a.mov_rm(R8, RBP, -24)
        a.inc_r(R8)                        # child depth = parent + 1
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_value")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_json_array.bad")
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(R8, RBP, -8)
        a.cmp_rr(RAX, R8)
        a.jcc("ae", "rt_json_array.bad")
        a.movzx_r32_rm8(R9, RAX, 0)
        a.mov_ri32(R10, 93)
        a.cmp_rr(R9, R10)
        a.jcc("e", "rt_json_array.close")
        a.mov_ri32(R10, 44)                # ,
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_json_array.bad")
        a.inc_r(RAX)
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.jmp("rt_json_array.value")
        a.label("rt_json_array.close_now")
        a.mov_rm(RAX, RBP, -16)
        a.label("rt_json_array.close")
        a.lea(RAX, RAX, 1)
        a.leave()
        a.ret()
        a.label("rt_json_array.bad")
        a.xor_rr(RAX, RAX)
        a.leave()
        a.ret()

        a.label("rt_json_object")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(48)
        a.mov_mr(RBP, -8, RDX)
        a.mov_mr(RBP, -24, R8)             # container depth
        a.lea(R8, RCX, 1)
        a.mov_rr(RCX, R8)
        a.call("rt_json_ws")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(R8, RBP, -8)
        a.cmp_rr(RAX, R8)
        a.jcc("ae", "rt_json_object.bad")
        a.movzx_r32_rm8(R9, RAX, 0)
        a.mov_ri32(R10, 125)               # }
        a.cmp_rr(R9, R10)
        a.jcc("e", "rt_json_object.close_now")
        a.label("rt_json_object.member")
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_string")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_json_object.bad")
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.mov_rm(R8, RBP, -8)
        a.cmp_rr(RAX, R8)
        a.jcc("ae", "rt_json_object.bad")
        a.movzx_r32_rm8(R9, RAX, 0)
        a.mov_ri32(R10, 58)                # :
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_json_object.bad")
        a.inc_r(RAX)
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.mov_rm(R8, RBP, -24)
        a.inc_r(R8)                        # child depth = parent + 1
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_value")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_json_object.bad")
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(R8, RBP, -8)
        a.cmp_rr(RAX, R8)
        a.jcc("ae", "rt_json_object.bad")
        a.movzx_r32_rm8(R9, RAX, 0)
        a.mov_ri32(R10, 125)
        a.cmp_rr(R9, R10)
        a.jcc("e", "rt_json_object.close")
        a.mov_ri32(R10, 44)                # ,
        a.cmp_rr(R9, R10)
        a.jcc("ne", "rt_json_object.bad")
        a.inc_r(RAX)
        a.mov_rr(RCX, RAX)
        a.mov_rm(RDX, RBP, -8)
        a.call("rt_json_ws")
        a.jmp("rt_json_object.member")
        a.label("rt_json_object.close_now")
        a.mov_rm(RAX, RBP, -16)
        a.label("rt_json_object.close")
        a.lea(RAX, RAX, 1)
        a.leave()
        a.ret()
        a.label("rt_json_object.bad")
        a.xor_rr(RAX, RAX)
        a.leave()
        a.ret()

        # Dynamic value (any element tag) to owned immutable str header.
        # printif(dynamic str) follows direct printif(str): contents only.
        a.label("rt_any_printable")
        a.mov_rm(R10, RCX, 0)
        a.mov_rm(R11, RCX, 8)
        a.mov_ri32(RDX, 5)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_anyp.str")
        a.jmp("rt_any_to_str")
        a.label("rt_anyp.str")
        a.mov_rr(RAX, R11)
        a.ret()

        a.label("rt_any_to_str")
        a.mov_rm(R10, RCX, 0)
        a.mov_rm(R11, RCX, 8)
        a.test_rr(R10, R10)
        a.jcc("e", "rt_any.int")
        a.mov_ri32(RDX, 1)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_any.loint")
        a.mov_ri32(RDX, 2)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_any.float")
        a.mov_ri32(RDX, 3)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_any.float")
        a.mov_ri32(RDX, 4)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_any.float")
        a.mov_ri32(RDX, 5)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_any.str")
        a.mov_ri32(RDX, 6)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_any.list")
        a.lea_rip(RCX, "rt.err.list.tag")
        a.jmp("rt_die")
        a.label("rt_any.int")
        a.mov_rr(RCX, R11)
        a.jmp("rt_int_to_str")
        a.label("rt_any.loint")
        a.mov_rr(RCX, R11)
        a.jmp("rt_loint_to_str")
        a.label("rt_any.float")
        a.mov_rr(RAX, R11)
        a.mov_ri32(RDX, 2)
        a.cmp_rr(R10, RDX)
        a.jcc("ne", "rt_any.f64")
        self._sse_movd_xmm_gpr(0, RAX)
        self._sse_convert("cvtss2sd", 0, 0)
        self._sse_movq_gpr_xmm(RAX, 0)
        a.label("rt_any.f64")
        a.mov_rr(RCX, RAX)
        a.jmp("rt_float_to_str")
        a.label("rt_any.str")
        a.mov_rr(RCX, R11)
        a.jmp("rt_str_quote")
        a.label("rt_any.list")
        a.mov_rr(RCX, R11)
        a.jmp("rt_list_to_str")

        # Display [element, ...].  String elements are quoted; nested lists
        # recurse.  Element order is dense insertion order; no hash involved.
        a.label("rt_list_to_str")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(80)
        a.mov_mr(RBP, -8, RCX)
        a.lea_rip(RAX, "rt.list.open")
        a.mov_mr(RBP, -16, RAX)        # current output header
        a.xor_rr(RAX, RAX)
        a.mov_mr(RBP, -24, RAX)        # index
        a.label("rt_lt.loop")
        a.mov_rm(RCX, RBP, -8)
        a.mov_rm(RAX, RCX, 0)
        a.mov_rm(RDX, RBP, -24)
        a.cmp_rr(RDX, RAX)
        a.jcc("ae", "rt_lt.done")
        a.test_rr(RDX, RDX)
        a.jcc("e", "rt_lt.no_comma")
        a.mov_rm(RCX, RBP, -16)
        a.lea_rip(RDX, "rt.list.comma")
        a.call("rt_str_concat")
        a.mov_mr(RBP, -16, RAX)
        a.label("rt_lt.no_comma")
        a.mov_rm(RCX, RBP, -8)
        a.mov_rm(R11, RCX, 16)
        a.mov_rm(RDX, RBP, -24)
        a.mov_rr(RAX, RDX)
        a.shl_imm(RAX, 4)
        a.add_rr(R11, RAX)
        a.mov_mr(RBP, -32, R11)        # element pair address
        a.mov_rm(R10, R11, 0)
        a.mov_ri32(RDX, 5)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_lt.str")
        a.mov_ri32(RDX, 6)
        a.cmp_rr(R10, RDX)
        a.jcc("e", "rt_lt.list")
        a.mov_rr(RCX, R11)
        a.call("rt_any_to_str")
        a.jmp("rt_lt.got")
        a.label("rt_lt.str")
        a.mov_rm(RCX, R11, 8)
        a.call("rt_str_quote")
        a.jmp("rt_lt.got")
        a.label("rt_lt.list")
        a.mov_rm(RCX, R11, 8)
        a.call("rt_list_to_str")
        a.label("rt_lt.got")
        a.mov_rr(RDX, RAX)
        a.mov_rm(RCX, RBP, -16)
        a.call("rt_str_concat")
        a.mov_mr(RBP, -16, RAX)
        a.mov_rm(RAX, RBP, -24)
        a.inc_r(RAX)
        a.mov_mr(RBP, -24, RAX)
        a.jmp("rt_lt.loop")
        a.label("rt_lt.done")
        a.mov_rm(RCX, RBP, -16)
        a.lea_rip(RDX, "rt.list.close")
        a.call("rt_str_concat")
        a.leave()
        a.ret()

        # -- Experimental self-hosting environment builtins -----------------
        # These helpers use only Win32 kernel32 imports and our arena.  They
        # are intentionally narrow bootstrap tools, not a frozen stdlib ABI.
        a.label("rt_any_to_int")
        a.mov_rm(RAX, RCX, 0)
        a.xor_rr(RDX, RDX)
        a.cmp_rr(RAX, RDX)
        a.jcc("ne", "rt_any_to_int.bad")
        a.mov_rm(RAX, RCX, 8)
        a.ret()
        a.label("rt_any_to_int.bad")
        a.lea_rip(RCX, "rt.err.boot.anyint")
        a.jmp("rt_die")

        # RCX=str header, RDX=int byte index -> RAX zero-extended raw byte.
        a.label("rt_byte_at")
        a.mov_rm(RAX, RCX, 0)
        a.test_rr(RDX, RDX)
        a.jcc("s", "rt_byte_at.bad")
        a.cmp_rr(RDX, RAX)
        a.jcc("ae", "rt_byte_at.bad")
        a.lea(RCX, RCX, 8)
        a.add_rr(RCX, RDX)
        a.movzx_r32_rm8(RAX, RCX, 0)
        a.ret()
        a.label("rt_byte_at.bad")
        a.lea_rip(RCX, "rt.err.boot.index")
        a.jmp("rt_die")

        # RCX=raw list of int 0..255 -> RAX=fresh byte string header, no UTF-8
        # validation and no text formatting.  Used only by bootstrap output.
        a.label("rt_bytes_from_list")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(48)
        a.mov_mr(RBP, -8, RCX)
        a.mov_rm(R8, RCX, 0)
        a.mov_mr(RBP, -16, R8)
        a.lea(RCX, R8, 8)
        a.call("rt_alloc")
        a.mov_mr(RBP, -24, RAX)
        a.mov_rm(RDX, RBP, -16)
        a.mov_mr(RAX, 0, RDX)
        a.xor_rr(R10, R10)
        a.label("rt_bfl.loop")
        a.mov_rm(RDX, RBP, -16)
        a.cmp_rr(R10, RDX)
        a.jcc("ae", "rt_bfl.done")
        a.mov_rm(R11, RBP, -8)
        a.mov_rm(R11, R11, 16)
        a.mov_rr(RAX, R10)
        a.shl_imm(RAX, 4)
        a.add_rr(R11, RAX)
        a.mov_rm(RAX, R11, 0)
        a.xor_rr(RDX, RDX)
        a.cmp_rr(RAX, RDX)
        a.jcc("ne", "rt_bfl.bad")
        a.mov_rm(RAX, R11, 8)
        a.mov_ri32(RDX, 255)
        a.cmp_rr(RAX, RDX)
        a.jcc("a", "rt_bfl.bad")
        a.mov_rm(RDX, RBP, -24)
        a.lea(RDX, RDX, 8)
        a.add_rr(RDX, R10)
        a.mov_mr8(RDX, 0, RAX)
        a.inc_r(R10)
        a.jmp("rt_bfl.loop")
        a.label("rt_bfl.done")
        a.mov_rm(RAX, RBP, -24)
        a.leave()
        a.ret()
        a.label("rt_bfl.bad")
        a.leave()
        a.lea_rip(RCX, "rt.err.boot.bytes")
        a.jmp("rt_die")

        # RCX=path str header -> RAX=list of ints 0..255.  Reads bytes into an
        # arena array, then expands in place from high index to low index into
        # 16-byte tagged pairs {tag=0, payload=byte}; never calls a C runtime.
        a.label("rt_read_file_bytes")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(128)
        a.mov_mr(RBP, -8, RCX)
        a.call("rt_utf8_to_wide")
        a.mov_mr(RBP, -16, RAX)
        a.xor_rr(RAX, RAX)
        a.mov_mr(RSP, 32, RAX)
        a.mov_ri32(RDX, 128)
        a.mov_mr(RSP, 40, RDX)
        a.xor_rr(RDX, RDX)
        a.mov_mr(RSP, 48, RDX)
        a.mov_rm(RCX, RBP, -16)
        a.mov_ri32(RDX, 0x80000000)       # GENERIC_READ
        a.mov_ri32(R8, 1)                  # FILE_SHARE_READ
        a.xor_rr(R9, R9)
        a.mov_ri32(RAX, 3)                 # OPEN_EXISTING
        a.mov_mr(RSP, 32, RAX)
        a.mov_ri32(RAX, 128)               # FILE_ATTRIBUTE_NORMAL
        a.mov_mr(RSP, 40, RAX)
        a.xor_rr(RAX, RAX)
        a.mov_mr(RSP, 48, RAX)
        a.call_rip("iat.CreateFileW")
        a.mov_ri(RDX, -1)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_rfb.bad_io")
        a.mov_mr(RBP, -24, RAX)
        a.lea(RDX, RBP, -40)
        a.mov_rr(RCX, RAX)
        a.call_rip("iat.GetFileSizeEx")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_rfb.bad_io")
        a.mov_rm(R8, RBP, -40)
        a.test_rr(R8, R8)
        a.jcc("s", "rt_rfb.bad_size")
        a.mov_ri32(R10, ARENA_SIZE // 16)
        a.cmp_rr(R8, R10)
        a.jcc("a", "rt_rfb.bad_size")
        a.mov_mr(RBP, -48, R8)
        a.test_rr(R8, R8)
        a.jcc("e", "rt_rfb.empty")
        a.mov_rr(RCX, R8)
        a.shl_imm(RCX, 4)
        a.call("rt_alloc")
        a.mov_mr(RBP, -56, RAX)
        a.mov_rm(RDX, RBP, -56)
        a.mov_rm(R8, RBP, -48)
        a.lea(R9, RBP, -64)
        a.xor_rr(R11, R11)
        a.mov_mr(RBP, -64, R11)          # ReadFile writes only a DWORD here
        a.mov_mr(RSP, 32, R11)
        a.mov_rm(RCX, RBP, -24)
        a.call_rip("iat.ReadFile")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_rfb.bad_io")
        a.mov_rm(R8, RBP, -64)
        a.mov_rm(R9, RBP, -48)
        a.cmp_rr(R8, R9)
        a.jcc("ne", "rt_rfb.bad_io")
        a.mov_rm(RCX, RBP, -24)
        a.call_rip("iat.CloseHandle")
        # Expand bytes to tagged pairs in reverse, so destinations never
        # overwrite a source byte that still has to be read.
        a.mov_rm(R8, RBP, -48)
        a.label("rt_rfb.expand")
        a.test_rr(R8, R8)
        a.jcc("e", "rt_rfb.make_list")
        a.dec_r(R8)
        a.mov_rr(R9, R8)
        a.shl_imm(R9, 4)
        a.mov_rm(R10, RBP, -56)
        a.add_rr(R9, R10)
        a.mov_rr(R11, R10)
        a.add_rr(R11, R8)
        a.movzx_r32_rm8(RAX, R11, 0)
        a.xor_rr(R11, R11)
        a.mov_mr(R9, 0, R11)
        a.mov_mr(R9, 8, RAX)
        a.jmp("rt_rfb.expand")
        a.label("rt_rfb.make_list")
        a.call("rt_list_new")
        a.mov_rm(RDX, RBP, -48)
        a.mov_mr(RAX, 0, RDX)
        a.mov_mr(RAX, 8, RDX)
        a.mov_rm(RDX, RBP, -56)
        a.mov_mr(RAX, 16, RDX)
        a.leave()
        a.ret()
        a.label("rt_rfb.empty")
        a.mov_rm(RCX, RBP, -24)
        a.call_rip("iat.CloseHandle")
        a.call("rt_list_new")
        a.leave()
        a.ret()
        a.label("rt_rfb.bad_size")
        a.lea_rip(RCX, "rt.err.boot.size")
        a.leave()
        a.jmp("rt_die")
        a.label("rt_rfb.bad_io")
        a.lea_rip(RCX, "rt.err.boot.io")
        a.leave()
        a.jmp("rt_die")

        # RCX=path str, RDX=data bytes header -> writes exactly all bytes
        # (create/truncate), using Win32 CreateFileW/WriteFile/CloseHandle.
        a.label("rt_write_file_bytes")
        a.push_r(RBP)
        a.mov_rr(RBP, RSP)
        a.sub_rsp(96)
        a.mov_mr(RBP, -8, RDX)
        a.mov_rm(R8, RDX, 0)
        a.mov_mr(RBP, -16, R8)
        a.call("rt_utf8_to_wide")
        a.mov_mr(RBP, -24, RAX)
        a.xor_rr(R11, R11)
        a.mov_mr(RSP, 32, R11)
        a.mov_ri32(RAX, 128)
        a.mov_mr(RSP, 40, RAX)
        a.xor_rr(RAX, RAX)
        a.mov_mr(RSP, 48, RAX)
        a.mov_rm(RCX, RBP, -24)
        a.mov_ri32(RDX, 0x40000000)       # GENERIC_WRITE
        a.xor_rr(R8, R8)
        a.xor_rr(R9, R9)
        a.mov_ri32(RAX, 2)                 # CREATE_ALWAYS
        a.mov_mr(RSP, 32, RAX)
        a.call_rip("iat.CreateFileW")
        a.mov_ri(RDX, -1)
        a.cmp_rr(RAX, RDX)
        a.jcc("e", "rt_wfb.bad_io")
        a.mov_mr(RBP, -32, RAX)
        a.mov_rm(RAX, RBP, -8)
        a.lea(RDX, RAX, 8)
        a.mov_rm(R8, RBP, -16)
        a.lea(R9, RBP, -40)
        a.xor_rr(R11, R11)
        a.mov_mr(RBP, -40, R11)          # WriteFile writes only a DWORD here
        a.mov_mr(RSP, 32, R11)
        a.mov_rm(RCX, RBP, -32)
        a.call_rip("iat.WriteFile")
        a.test_rr(RAX, RAX)
        a.jcc("e", "rt_wfb.bad_io")
        a.mov_rm(R8, RBP, -40)
        a.mov_rm(R9, RBP, -16)
        a.cmp_rr(R8, R9)
        a.jcc("ne", "rt_wfb.bad_io")
        a.mov_rm(RCX, RBP, -32)
        a.call_rip("iat.CloseHandle")
        a.leave()
        a.ret()
        a.label("rt_wfb.bad_io")
        a.lea_rip(RCX, "rt.err.boot.io")
        a.leave()
        a.jmp("rt_die")

    # -- native SSE2 helpers -----------------------------------------
    # Only XMM0/XMM1 are used, as volatile scratch registers inside one IR
    # operation.  Floating values in X slots and RAX are raw IEEE bit patterns.
    def _sse_movq_xmm_gpr(self, xmm: int, gpr: int) -> None:
        """MOVQ xmm, r64 (66 REX.W 0F 6E /r)."""
        rex = 0x48 | (4 if xmm >= 8 else 0) | (1 if gpr >= 8 else 0)
        self.a.emit(0x66, rex, 0x0F, 0x6E,
                    0xC0 | ((xmm & 7) << 3) | (gpr & 7))

    def _sse_movq_gpr_xmm(self, gpr: int, xmm: int) -> None:
        """MOVQ r64, xmm (66 REX.W 0F 7E /r)."""
        rex = 0x48 | (4 if xmm >= 8 else 0) | (1 if gpr >= 8 else 0)
        self.a.emit(0x66, rex, 0x0F, 0x7E,
                    0xC0 | ((xmm & 7) << 3) | (gpr & 7))

    def _sse_movd_xmm_gpr(self, xmm: int, gpr: int) -> None:
        """MOVD xmm, r32 (66 optional-REX 0F 6E /r)."""
        rex = 0x40 | (4 if xmm >= 8 else 0) | (1 if gpr >= 8 else 0)
        self.a.emit(0x66)
        if rex != 0x40:
            self.a.emit(rex)
        self.a.emit(0x0F, 0x6E, 0xC0 | ((xmm & 7) << 3) | (gpr & 7))

    def _sse_movd_gpr_xmm(self, gpr: int, xmm: int) -> None:
        """MOVD r32, xmm (66 optional-REX 0F 7E /r)."""
        rex = 0x40 | (4 if xmm >= 8 else 0) | (1 if gpr >= 8 else 0)
        self.a.emit(0x66)
        if rex != 0x40:
            self.a.emit(rex)
        self.a.emit(0x0F, 0x7E, 0xC0 | ((xmm & 7) << 3) | (gpr & 7))

    def _sse_cvtsi2sd(self, xmm: int, gpr: int) -> None:
        """CVTSI2SD xmm, r/m64 (F2 REX.W 0F 2A /r)."""
        rex = 0x48 | (4 if xmm >= 8 else 0) | (1 if gpr >= 8 else 0)
        self.a.emit(0xF2, rex, 0x0F, 0x2A,
                    0xC0 | ((xmm & 7) << 3) | (gpr & 7))

    def _sse_cvtsi2ss(self, xmm: int, gpr: int) -> None:
        """CVTSI2SS xmm, r/m64 (F3 REX.W 0F 2A /r)."""
        rex = 0x48 | (4 if xmm >= 8 else 0) | (1 if gpr >= 8 else 0)
        self.a.emit(0xF3, rex, 0x0F, 0x2A,
                    0xC0 | ((xmm & 7) << 3) | (gpr & 7))

    def _sse_cvttsd2si(self, gpr: int, xmm: int) -> None:
        """CVTTSD2SI r64, xmm (F2 REX.W 0F 2C /r), truncation toward zero."""
        rex = 0x48 | (4 if gpr >= 8 else 0) | (1 if xmm >= 8 else 0)
        self.a.emit(0xF2, rex, 0x0F, 0x2C,
                    0xC0 | ((gpr & 7) << 3) | (xmm & 7))

    def _sse_cvttss2si(self, gpr: int, xmm: int) -> None:
        """CVTTSS2SI r64, xmm (F3 REX.W 0F 2C /r), truncation toward zero."""
        rex = 0x48 | (4 if gpr >= 8 else 0) | (1 if xmm >= 8 else 0)
        self.a.emit(0xF3, rex, 0x0F, 0x2C,
                    0xC0 | ((gpr & 7) << 3) | (xmm & 7))

    def _sse_convert(self, name: str, dst: int, src: int) -> None:
        prefix, opcode = {
            "cvtss2sd": (0xF3, 0x5A),
            "cvtsd2ss": (0xF2, 0x5A),
        }[name]
        self.a.emit(prefix, 0x0F, opcode,
                    0xC0 | ((dst & 7) << 3) | (src & 7))

    def _sse_op(self, name: str, dst: int, src: int) -> None:
        ops = {
            "addss": (0xF3, 0x58), "subss": (0xF3, 0x5C),
            "mulss": (0xF3, 0x59), "divss": (0xF3, 0x5E),
            "addsd": (0xF2, 0x58), "subsd": (0xF2, 0x5C),
            "mulsd": (0xF2, 0x59), "divsd": (0xF2, 0x5E),
        }
        prefix, opcode = ops[name]
        self.a.emit(prefix, 0x0F, opcode,
                    0xC0 | ((dst & 7) << 3) | (src & 7))

    def _sse_ucomisd(self, dst: int, src: int) -> None:
        self.a.emit(0x66, 0x0F, 0x2E,
                    0xC0 | ((dst & 7) << 3) | (src & 7))

    def _sse_ucomiss(self, dst: int, src: int) -> None:
        self.a.emit(0x0F, 0x2E,
                    0xC0 | ((dst & 7) << 3) | (src & 7))

    def _fp_load_bits(self, ty: XType, gpr: int, xmm: int = 0) -> None:
        if ty is XType.FLOAT:
            self._sse_movd_xmm_gpr(xmm, gpr)
        else:
            self._sse_movq_xmm_gpr(xmm, gpr)

    def _fp_store_bits(self, ty: XType, gpr: int, xmm: int = 0) -> None:
        if ty is XType.FLOAT:
            self._sse_movd_gpr_xmm(gpr, xmm)
        else:
            self._sse_movq_gpr_xmm(gpr, xmm)

    def _fp_fail(self, ty: XType, suffix: str) -> None:
        self.a.lea_rip(RCX, f"rt.err.{ty.value}.{suffix}")
        # These checks live inside an ordinary native frame, whose stack is
        # aligned before a call.  Enter rt_die with a real call (it never
        # returns) so the Win32 calls in the fatal reporter stay aligned.
        # Runtime helpers which already own a CALL frame keep tail-jumping.
        self.a.call("rt_die")

    def _fp_check_range(self, ty: XType, suffix: str) -> None:
        """Reject NaN/Inf and closed-range overflow; preserve RAX on success."""
        a = self.a
        if ty is XType.FLOAT:
            a.mov_rr(R11, RAX)
            a.mov_ri32(R10, 0x7FFFFFFF)
            a.and_rr(R11, R10)
            a.mov_ri32(R10, 0x4F800000)          # +2**32 in binary32
        else:
            a.mov_rr(R11, RAX)
            a.mov_ri(R10, 0x7FFFFFFFFFFFFFFF)
            a.and_rr(R11, R10)
            a.mov_ri(R10, 0x41F0000000000000)    # +2**32 in binary64
        a.cmp_rr(R11, R10)
        ok = self._fresh("fp.range.ok")
        a.jcc("be", ok)
        self._fp_fail(ty, suffix)
        a.label(ok)

    def _fp_error_suffix(self, op: str) -> str:
        return {"+": "add", "-": "sub", "*": "mul", "/": "div"}.get(op, "neg")

    def _fp_to_double_bits(self, ty: XType) -> None:
        """Normalize a floating value in RAX to binary64 bits in RAX."""
        if ty is XType.FLOAT:
            self._sse_movd_xmm_gpr(0, RAX)
            self._sse_convert("cvtss2sd", 0, 0)
            self._sse_movq_gpr_xmm(RAX, 0)

    def _emit_as_double_bits(self, expr: IRExpr) -> None:
        """Evaluate any numeric expression and leave a binary64 bit pattern."""
        self._emit_expr(expr)
        if expr.ty is XType.FLOAT:
            self._fp_to_double_bits(expr.ty)
        elif expr.ty is XType.INT:
            self._sse_cvtsi2sd(0, RAX)
            self._sse_movq_gpr_xmm(RAX, 0)
        elif expr.ty is XType.LOINT:
            self.a.mov_rr(RCX, RAX)
            self.a.call("rt_loint_to_double")
        elif expr.ty not in (XType.FLOATS, XType.DOUBLE):
            self._unsupported(f"{expr.ty.value} 作为浮点比较操作数")

    # -- expressions --------------------------------------------------
    def _emit_box(self, expr: IRExpr) -> None:
        """Evaluate one element value into a tagged 16-byte heap pair."""
        a = self.a
        assert a is not None
        if expr.ty is XType.ANY:
            # A dynamic element is already a tagged, freshly-owned box.
            self._emit_expr(expr)
            return
        slot = self._push()
        a.mov_ri32(RCX, 16)
        a.call("rt_alloc")
        a.mov_mr(RBP, self._scratch(slot), RAX)
        self._emit_expr(expr)
        a.mov_rr(R11, RAX)
        a.mov_rm(RCX, RBP, self._scratch(slot))
        tag = {
            XType.INT: 0, XType.BOOL: 0, XType.LOINT: 1,
            XType.FLOAT: 2, XType.FLOATS: 3, XType.DOUBLE: 4,
            XType.STR: 5, XType.LIST: 6,
        }.get(expr.ty)
        if tag is None:
            self._unsupported(f"list 元素类型 {expr.ty.value}")
        a.mov_mi32(RCX, 0, tag)
        a.mov_mr(RCX, 8, R11)
        a.mov_rm(RAX, RBP, self._scratch(slot))
        self._pop()

    def _emit_expr(self, expr: IRExpr) -> None:
        a = self.a
        assert a is not None
        if isinstance(expr, IRIntConst):
            if expr.ty is XType.LOINT:
                a.lea_rip(RAX, self._loint_literal(expr.value))
                return
            if expr.ty is not XType.INT:
                self._unsupported(f"{expr.ty.value} 常量")
            a.mov_ri(RAX, expr.value)
            return
        if isinstance(expr, IRStrConst):
            a.lea_rip(RAX, self._literal(expr.value))
            return
        if isinstance(expr, IRBoolConst):
            a.mov_ri(RAX, 1 if expr.value else 0)
            return
        if isinstance(expr, IRFloatConst):
            value = float(expr.value)
            if expr.ty is XType.FLOAT:
                bits = struct.unpack("<I", struct.pack("<f", value))[0]
                a.mov_ri32(RAX, bits)
            elif expr.ty in (XType.FLOATS, XType.DOUBLE):
                bits = struct.unpack("<Q", struct.pack("<d", value))[0]
                a.mov_ri(RAX, bits)
            else:
                self._unsupported(f"{expr.ty.value} 常量")
            return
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
            if expr.ty in FLOAT_TYPES:
                self._emit_expr(expr.operand)
                if expr.ty is XType.FLOAT:
                    a.mov_ri32(R11, 0x80000000)
                else:
                    a.mov_ri(R11, 0x8000000000000000)
                a.xor_rr(RAX, R11)
                return
            if expr.ty not in (XType.INT, XType.LOINT):
                self._unsupported(f"{expr.ty.value} 一元负号")
            self._emit_expr(expr.operand)
            a.mov_rr(RCX, RAX)
            a.call("rt_neg_int" if expr.ty is XType.INT else "rt_loint_neg")
            return
        if isinstance(expr, IRUnaryNot):
            self._assert_type(expr.ty, "逻辑非")
            if expr.operand.ty is not XType.BOOL:
                self._unsupported("非 bool 的逻辑非")
            self._emit_expr(expr.operand)
            a.test_rr(RAX, RAX)
            a.setcc_al("e")
            a.movzx_eax_al()
            return
        if isinstance(expr, IRLogical):
            self._assert_type(expr.ty, "逻辑运算")
            if expr.op not in {"&&", "||"} or expr.left.ty is not XType.BOOL \
                    or expr.right.ty is not XType.BOOL:
                self._unsupported("逻辑运算的操作数或符号")
            # Short-circuit: the right-hand expression is emitted only in
            # the path where the left value does not already decide.
            short = self._fresh("logic.short")
            done = self._fresh("logic.done")
            self._emit_expr(expr.left)
            a.test_rr(RAX, RAX)
            a.jcc("e" if expr.op == "&&" else "ne", short)
            self._emit_expr(expr.right)
            a.test_rr(RAX, RAX)
            a.setcc_al("ne")
            a.movzx_eax_al()
            a.jmp(done)
            a.label(short)
            a.mov_ri(RAX, 0 if expr.op == "&&" else 1)
            a.label(done)
            return
        if isinstance(expr, IRBinary):
            self._assert_type(expr.ty, "二元表达式")
            if expr.op in ("+", "-", "*", "/", "%"):
                if expr.ty in FLOAT_TYPES:
                    if expr.op == "%":
                        self._unsupported(f"{expr.ty.value} 取模")
                    self._emit_expr(expr.left)
                    slot = self._push()
                    a.mov_mr(RBP, self._scratch(slot), RAX)
                    self._emit_expr(expr.right)
                    a.mov_rr(RDX, RAX)
                    if expr.op == "/":
                        a.mov_rr(R11, RDX)
                        if expr.ty is XType.FLOAT:
                            a.mov_ri32(R10, 0x7FFFFFFF)
                        else:
                            a.mov_ri(R10, 0x7FFFFFFFFFFFFFFF)
                        a.and_rr(R11, R10)
                        nonzero = self._fresh("fp.div.nonzero")
                        a.test_rr(R11, R11)
                        a.jcc("ne", nonzero)
                        self._fp_fail(expr.ty, "zero")
                        a.label(nonzero)
                    a.mov_rm(RAX, RBP, self._scratch(slot))
                    self._pop()
                    self._fp_load_bits(expr.ty, RAX, 0)
                    self._fp_load_bits(expr.ty, RDX, 1)
                    suffix = self._fp_error_suffix(expr.op)
                    opname = {"+": "add", "-": "sub", "*": "mul",
                              "/": "div"}[expr.op]
                    self._sse_op(opname + ("ss" if expr.ty is XType.FLOAT else "sd"),
                                 0, 1)
                    self._fp_store_bits(expr.ty, RAX, 0)
                    self._fp_check_range(expr.ty, suffix)
                    return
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
                if expr.ty not in (XType.INT, XType.LOINT):
                    self._unsupported(f"{expr.ty.value} 运算")
                self._emit_expr(expr.left)
                slot = self._push()
                a.mov_mr(RBP, self._scratch(slot), RAX)
                self._emit_expr(expr.right)
                a.mov_rr(RDX, RAX)
                a.mov_rm(RCX, RBP, self._scratch(slot))
                self._pop()
                if expr.ty is XType.LOINT:
                    helper = {"+": "rt_loint_add", "-": "rt_loint_sub",
                              "*": "rt_loint_mul", "/": "rt_loint_div",
                              "%": "rt_loint_mod"}[expr.op]
                else:
                    helper = {"+": "rt_add_int", "-": "rt_sub_int", "*": "rt_mul_int",
                              "/": "rt_div_int", "%": "rt_mod_int"}[expr.op]
                a.call(helper)
                if expr.ty is XType.LOINT and expr.op in ("/", "%"):
                    # The shared signed-128 helper returns quotient in RAX,
                    # remainder in RDX; expose the selected one as the value.
                    if expr.op == "%":
                        a.mov_rr(RAX, RDX)
                return
            self._unsupported(f"运算符 {expr.op}")
        if isinstance(expr, IRCall):
            self._assert_type(expr.ty, "调用")
            self._emit_call(expr)
            return
        if isinstance(expr, IRIntToStr):
            self._assert_type(expr.value.ty, "整数转文本")
            if expr.value.ty not in (XType.INT, XType.LOINT):
                self._unsupported("非 int 的整数转文本")
            self._emit_expr(expr.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_int_to_str" if expr.value.ty is XType.INT else "rt_loint_to_str")
            return
        if isinstance(expr, IRNumberToStr):
            if expr.value.ty not in FLOAT_TYPES:
                self._unsupported(f"{expr.value.ty.value} 数值转文本")
            self._emit_expr(expr.value)
            self._fp_to_double_bits(expr.value.ty)
            a.mov_rr(RCX, RAX)
            a.call("rt_float_to_str")
            return
        if isinstance(expr, IRBoolToStr):
            if expr.value.ty is not XType.BOOL:
                self._unsupported("非 bool 的布尔转文本")
            if isinstance(expr.value, IRBoolConst):
                text = ('"True"' if expr.value.value else '"False"') \
                    if expr.value.spelling in ("True", "False") \
                    else f'"{expr.value.spelling}"'
                a.lea_rip(RAX, self._literal(text))
                return
            when_false = self._fresh("bool.str.false")
            done = self._fresh("bool.str.done")
            self._emit_expr(expr.value)
            a.test_rr(RAX, RAX)
            a.jcc("e", when_false)
            a.lea_rip(RAX, self._literal('"True"'))
            a.jmp(done)
            a.label(when_false)
            a.lea_rip(RAX, self._literal('"False"'))
            a.label(done)
            return
        if isinstance(expr, IRStrQuote):
            if expr.value.ty is not XType.STR:
                self._unsupported("非 str 的字符串转文本")
            self._emit_expr(expr.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_str_quote")
            return
        if isinstance(expr, IRStrLen):
            if expr.value.ty is not XType.STR:
                self._unsupported(f"len({expr.value.ty.value})")
            self._emit_expr(expr.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_str_len")
            return
        if isinstance(expr, IRListLiteral):
            slot = self._push()
            a.call("rt_list_new")
            a.mov_mr(RBP, self._scratch(slot), RAX)
            for item in expr.items:
                self._emit_box(item)
                a.mov_rr(RDX, RAX)
                a.mov_rm(RCX, RBP, self._scratch(slot))
                a.call("rt_list_append")
            a.mov_rm(RAX, RBP, self._scratch(slot))
            self._pop()
            return
        if isinstance(expr, IRListLen):
            if expr.value.ty is not XType.LIST:
                self._unsupported(f"len({expr.value.ty.value})")
            self._emit_expr(expr.value)
            a.mov_rm(RAX, RAX, 0)
            return
        if isinstance(expr, IRListIndex):
            if expr.value.ty is not XType.LIST or expr.index.ty is not XType.INT:
                self._unsupported("list 索引类型")
            self._emit_expr(expr.value)
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_expr(expr.index)
            a.mov_rr(RDX, RAX)
            a.mov_rm(RCX, RBP, self._scratch(slot))
            self._pop()
            a.call("rt_list_get")
            return
        if isinstance(expr, IRListToStr):
            if expr.value.ty is not XType.LIST:
                self._unsupported("str(list) 参数")
            self._emit_expr(expr.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_list_to_str")
            return
        if isinstance(expr, IRAnyToStr):
            if expr.value.ty is not XType.ANY:
                self._unsupported("str(any) 参数")
            self._emit_expr(expr.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_any_to_str")
            return
        if isinstance(expr, IRConvert):
            self._assert_type(expr.ty, "显式转换")
            source = expr.value.ty
            target = expr.ty
            if source is target:
                self._emit_expr(expr.value)
                return
            if target is XType.INT and source is XType.ANY:
                self._emit_expr(expr.value)
                a.mov_rr(RCX, RAX)
                a.call("rt_any_to_int")
                return
            if expr.ty is XType.INT and expr.value.ty is XType.INT:
                self._emit_expr(expr.value)
                return
            if expr.ty is XType.LOINT and expr.value.ty is XType.INT:
                self._emit_expr(expr.value)
                a.mov_rr(RCX, RAX)
                a.call("rt_loint_from_i64")
                return
            if expr.ty is XType.INT and expr.value.ty is XType.LOINT:
                self._emit_expr(expr.value)
                a.mov_rr(RCX, RAX)
                a.call("rt_loint_to_int")
                return
            if target in FLOAT_TYPES:
                if source is XType.INT:
                    self._emit_expr(expr.value)
                    if target is XType.FLOAT:
                        self._sse_cvtsi2ss(0, RAX)
                        self._sse_movd_gpr_xmm(RAX, 0)
                    else:
                        self._sse_cvtsi2sd(0, RAX)
                        self._sse_movq_gpr_xmm(RAX, 0)
                    self._fp_check_range(target, "conv")
                    return
                if source is XType.LOINT:
                    self._emit_expr(expr.value)
                    a.mov_rr(RCX, RAX)
                    a.lea_rip(RDX, f"rt.err.{target.value}.conv")
                    a.call("rt_loint_to_fdouble")
                    if target is XType.FLOAT:
                        self._sse_convert("cvtsd2ss", 0, 0)
                        self._sse_movd_gpr_xmm(RAX, 0)
                    self._fp_check_range(target, "conv")
                    return
                if source in FLOAT_TYPES:
                    self._emit_expr(expr.value)
                    if source is XType.FLOAT and target is not XType.FLOAT:
                        self._sse_movd_xmm_gpr(0, RAX)
                        self._sse_convert("cvtss2sd", 0, 0)
                        self._sse_movq_gpr_xmm(RAX, 0)
                    elif source is not XType.FLOAT and target is XType.FLOAT:
                        self._sse_movq_xmm_gpr(0, RAX)
                        self._sse_convert("cvtsd2ss", 0, 0)
                        self._sse_movd_gpr_xmm(RAX, 0)
                    self._fp_check_range(target, "conv")
                    return
                self._unsupported(f"{source.value} → {target.value} 转换")
            if target is XType.INT and source in FLOAT_TYPES:
                self._emit_expr(expr.value)
                self._fp_load_bits(source, RAX, 0)
                if source is XType.FLOAT:
                    self._sse_cvttss2si(RAX, 0)
                else:
                    self._sse_cvttsd2si(RAX, 0)
                # Truncation happens first.  INT64_MIN is also the hardware
                # indefinite result for NaN/Inf/overflow, and lies outside the
                # X int range, so a signed range check catches every failure.
                bad = self._fresh("f2i.range.bad")
                ok = self._fresh("f2i.range.ok")
                a.mov_ri(R10, INT_MIN)
                a.cmp_rr(RAX, R10)
                a.jcc("l", bad)
                a.mov_ri(R10, INT_MAX)
                a.cmp_rr(RAX, R10)
                a.jcc("le", ok)
                a.label(bad)
                a.lea_rip(RCX, "rt.err.loint.to_int")
                a.call("rt_die")
                a.label(ok)
                return
            if target is XType.LOINT and source in FLOAT_TYPES:
                self._emit_expr(expr.value)
                if source is XType.FLOAT:
                    self._sse_movd_xmm_gpr(0, RAX)
                    self._sse_convert("cvtss2sd", 0, 0)
                    self._sse_movq_gpr_xmm(RCX, 0)
                else:
                    a.mov_rr(RCX, RAX)
                a.call("rt_f64_to_loint")
                return
            self._unsupported(f"{source.value} → {target.value} 转换")
        if isinstance(expr, IRCompare):
            self._emit_compare(expr)
            return
        self._unsupported(f"表达式节点 {type(expr).__name__}")

    def _emit_compare(self, expr: IRExpr) -> None:
        a = self.a
        assert a is not None
        if not isinstance(expr, IRCompare):
            # X-0.1.5 bool variables/literals are already canonical 0/1.
            self._emit_expr(expr)
            return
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
        if expr.left.ty in FLOAT_TYPES or expr.right.ty in FLOAT_TYPES:
            self._emit_as_double_bits(expr.left)
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_as_double_bits(expr.right)
            a.mov_rr(RDX, RAX)
            a.mov_rm(RAX, RBP, self._scratch(slot))
            self._pop()
            self._sse_movq_xmm_gpr(0, RAX)
            self._sse_movq_xmm_gpr(1, RDX)
            self._sse_ucomisd(0, 1)
            cond = {"==": "e", "!=": "ne", "<": "b", "<=": "be",
                    ">": "a", ">=": "ae"}[expr.op]
            a.setcc_al(cond)
            a.movzx_eax_al()
            return
        numeric = (XType.INT, XType.LOINT)
        if expr.left.ty not in numeric or expr.right.ty not in numeric:
            self._unsupported("非数值比较（或混合类型）")
        if expr.left.ty is XType.LOINT or expr.right.ty is XType.LOINT:
            # Comparisons may mix int and loint (front-end rule); widen the
            # small side to a temporary signed-128 box, then compare both.
            self._emit_expr(expr.left)
            if expr.left.ty is XType.INT:
                a.mov_rr(RCX, RAX)
                a.call("rt_loint_from_i64")
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_expr(expr.right)
            if expr.right.ty is XType.INT:
                a.mov_rr(RCX, RAX)
                a.call("rt_loint_from_i64")
            a.mov_rr(RDX, RAX)
            a.mov_rm(RCX, RBP, self._scratch(slot))
            self._pop()
            a.call("rt_loint_cmp")
            a.xor_rr(R11, R11)
            a.cmp_rr(RAX, R11)
            cond = {"==": "e", "!=": "ne", "<": "l", "<=": "le", ">": "g", ">=": "ge"}[expr.op]
            a.setcc_al(cond)
            a.movzx_eax_al()
            return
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
        if expr.name == "__astdio_readline_raw":
            if expr.args or expr.ty is not XType.STR:
                self._unsupported(f"{expr.name} 的签名")
            a.call("rt_read_line")
            return
        if expr.name == "json.valid":
            if len(expr.args) != 1 or expr.args[0].ty is not XType.STR or expr.ty is not XType.BOOL:
                self._unsupported("json.valid 的签名")
            self._emit_expr(expr.args[0])
            a.mov_rr(RCX, RAX)
            a.call("rt_json_valid")
            return
        if expr.name == "json.stringify":
            if len(expr.args) != 1 or expr.args[0].ty is not XType.STR or expr.ty is not XType.STR:
                self._unsupported("json.stringify 的签名")
            self._emit_expr(expr.args[0])
            a.mov_rr(RCX, RAX)
            a.call("rt_json_stringify")
            return
        if expr.name == "json.decode_string":
            if len(expr.args) != 1 or expr.args[0].ty is not XType.STR or expr.ty is not XType.STR:
                self._unsupported("json.decode_string 的签名")
            self._emit_expr(expr.args[0])
            a.mov_rr(RCX, RAX)
            a.call("rt_json_decode_string")
            return
        if expr.name == "boot_byte_at":
            if (len(expr.args) != 2 or expr.args[0].ty is not XType.STR
                    or expr.args[1].ty is not XType.INT or expr.ty is not XType.INT):
                self._unsupported("boot_byte_at 的签名")
            self._emit_expr(expr.args[0])
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_expr(expr.args[1])
            a.mov_rr(RDX, RAX)
            a.mov_rm(RCX, RBP, self._scratch(slot))
            self._pop()
            a.call("rt_byte_at")
            return
        if expr.name == "boot_read_bytes":
            if len(expr.args) != 1 or expr.args[0].ty is not XType.STR or expr.ty is not XType.LIST:
                self._unsupported("boot_read_bytes 的签名")
            self._emit_expr(expr.args[0])
            a.mov_rr(RCX, RAX)
            a.call("rt_read_file_bytes")
            return
        if expr.name in {"boot_write_bytes", "boot_write_stdout"}:
            expected = (lambda args: len(args) == 2 and args[0].ty is XType.STR
                        and args[1].ty in (XType.LIST, XType.STR)) if expr.name == "boot_write_bytes" \
                else (lambda args: len(args) == 1 and args[0].ty in (XType.LIST, XType.STR))
            if not expected(expr.args) or expr.ty is not XType.UNIT:
                self._unsupported(f"{expr.name} 的签名")
            for arg in expr.args:
                self._emit_expr(arg)
                slot = self._push()
                a.mov_mr(RBP, self._scratch(slot), RAX)
            base = self.depth
            last = expr.args[-1]
            # Materialize a list as raw bytes.  A str is already a byte view.
            a.mov_rm(RAX, RBP, self._scratch(base - 1))
            if last.ty is XType.LIST:
                a.mov_rr(RCX, RAX)
                a.call("rt_bytes_from_list")
            a.mov_rr(RDX, RAX)
            if expr.name == "boot_write_bytes":
                a.mov_rm(RCX, RBP, self._scratch(base - 2))
                a.call("rt_write_file_bytes")
            else:
                a.mov_rr(RCX, RDX)
                a.call("rt_print")
            for _ in expr.args:
                self._pop()
            return
        key = expr.symbol or expr.name
        fn = self.functions.get(key)
        if fn is None:
            self._unsupported(f"外部/未知函数 {expr.name}")
        if isinstance(fn, IRFunction):
            if len(expr.args) != len(fn.parameter_names):
                self._unsupported(f"{expr.name} 调用实参数量")
        elif isinstance(fn, IRSumFunction):
            if len(expr.args) < 2:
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
        a.call("fn." + key)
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

    def _emit_printable(self, value: IRExpr) -> None:
        """Leave a pointer to the value's printable UTF-8 text in RAX."""
        a = self.a
        assert a is not None
        if value.ty is XType.STR:
            self._emit_expr(value)
        elif value.ty is XType.INT:
            self._emit_expr(value)
            a.mov_rr(RCX, RAX)
            a.call("rt_int_to_str")
        elif value.ty is XType.LOINT:
            self._emit_expr(value)
            a.mov_rr(RCX, RAX)
            a.call("rt_loint_to_str")
        elif value.ty in FLOAT_TYPES:
            self._emit_expr(value)
            self._fp_to_double_bits(value.ty)
            a.mov_rr(RCX, RAX)
            a.call("rt_float_to_str")
        elif value.ty is XType.BOOL:
            if isinstance(value, IRBoolConst):
                a.lea_rip(RAX, self._literal(value.spelling))
            else:
                when_false = self._fresh("bool.print.false")
                done = self._fresh("bool.print.done")
                self._emit_expr(value)
                a.test_rr(RAX, RAX)
                a.jcc("e", when_false)
                a.lea_rip(RAX, self._literal("True"))
                a.jmp(done)
                a.label(when_false)
                a.lea_rip(RAX, self._literal("False"))
                a.label(done)
        elif value.ty is XType.LIST:
            self._emit_expr(value)
            a.mov_rr(RCX, RAX)
            a.call("rt_list_to_str")
        elif value.ty is XType.ANY:
            self._emit_expr(value)
            a.mov_rr(RCX, RAX)
            a.call("rt_any_printable")
        else:
            self._unsupported(f"printif 的 {value.ty.value} 输出")

    def _emit_stmt(self, stmt: IRStmt) -> None:
        a = self.a
        assert a is not None
        assert self.return_label is not None
        if isinstance(stmt, IRAssign):
            self._assert_type(stmt.ty, "赋值")
            self._emit_expr(stmt.expression)
            self._store_var(stmt.name, stmt.ty)
            # X-0.1.5 (Aster's first-hand clarification): assigning a for
            # variable beyond its maximum ends that loop immediately, without
            # a further automatic increment.  Values inside the range continue
            # normally; a negative/new value is likewise handled by this test.
            if stmt.ty is XType.INT:
                for end, _step, binder, limit_slot in reversed(self.loops):
                    if binder == stmt.name and limit_slot is not None:
                        self._emit_expr(IRVar(stmt.name, XType.INT))
                        a.mov_rm(RDX, RBP, self._scratch(limit_slot))
                        a.cmp_rr(RAX, RDX)
                        a.jcc("g", end)
                        break
            return
        if isinstance(stmt, IRListAppend):
            self._emit_expr(stmt.target)
            slot = self._push()
            a.mov_mr(RBP, self._scratch(slot), RAX)
            self._emit_box(stmt.value)
            a.mov_rr(RDX, RAX)
            a.mov_rm(RCX, RBP, self._scratch(slot))
            self._pop()
            a.call("rt_list_append")
            return
        if isinstance(stmt, IRListSet):
            self._emit_expr(stmt.target)
            target_slot = self._push()
            a.mov_mr(RBP, self._scratch(target_slot), RAX)
            self._emit_expr(stmt.index)
            index_slot = self._push()
            a.mov_mr(RBP, self._scratch(index_slot), RAX)
            self._emit_box(stmt.value)
            a.mov_rr(R8, RAX)
            a.mov_rm(RDX, RBP, self._scratch(index_slot))
            a.mov_rm(RCX, RBP, self._scratch(target_slot))
            self._pop()
            self._pop()
            a.call("rt_list_set")
            return
        if isinstance(stmt, IRPrint):
            self._emit_printable(stmt.value)
            a.mov_rr(RCX, RAX)
            a.call("rt_print")
            a.call("rt_put_lf")
            return
        if isinstance(stmt, IRLink):
            # First-hand §31b confirms the two-operand text form: emit each
            # operand as its normal printable value between the full-width
            # comma U+FF0C.  A single trailing LF matches X's line-oriented
            # printif output; chain/storage/nesting remain undefined.
            self._emit_printable(stmt.left)
            a.mov_rr(RCX, RAX)
            a.call("rt_print")
            a.lea_rip(RAX, self._literal("，"))
            a.mov_rr(RCX, RAX)
            a.call("rt_print")
            self._emit_printable(stmt.right)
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
            self.loops.append((end, start, None, None))
            for child in stmt.body:
                self._emit_stmt(child)
            self.loops.pop()
            a.jmp(start)
            a.label(end)
            return
        if isinstance(stmt, IRFor):
            # Evaluate the maximum once, before the binder's implicit zero.
            limit_slot = self._push()
            self._emit_expr(stmt.limit)
            a.mov_mr(RBP, self._scratch(limit_slot), RAX)
            a.xor_rr(RAX, RAX)
            self._store_var(stmt.name, XType.INT)
            start = self._fresh("for.start")
            step = self._fresh("for.step")
            end = self._fresh("for.end")
            a.label(start)
            self._emit_expr(IRVar(stmt.name, XType.INT))
            a.mov_rm(RDX, RBP, self._scratch(limit_slot))
            a.cmp_rr(RAX, RDX)
            a.jcc("g", end)             # include i == maximum; negative max skips
            self.loops.append((end, step, stmt.name, limit_slot))
            for child in stmt.body:
                self._emit_stmt(child)
            self.loops.pop()
            a.label(step)               # continue arrives here, then normal +1
            self._emit_expr(IRVar(stmt.name, XType.INT))
            a.mov_rm(RDX, RBP, self._scratch(limit_slot))
            a.cmp_rr(RAX, RDX)
            a.jcc("g", end)             # a body assignment above max ends here
            a.mov_ri(R10, INT_MAX)
            a.cmp_rr(RAX, R10)
            a.jcc("e", end)             # no representable max+1 int: stop at L
            a.mov_rr(RCX, RAX)
            a.mov_ri(RDX, 1)
            a.call("rt_add_int")       # X-0.1.5 cyclic step; limit<INT_MAX here
            self._store_var(stmt.name, XType.INT)
            a.jmp(start)
            a.label(end)
            self._pop()
            return
        if isinstance(stmt, IRBreak):
            if not self.loops:
                self._unsupported("循环外 break")
            a.jmp(self.loops[-1][0])
            return
        if isinstance(stmt, IRContinue):
            if not self.loops:
                self._unsupported("循环外 continue")
            a.jmp(self.loops[-1][1])
            return
        if isinstance(stmt, IRReturn):
            if stmt.value is not None:
                self._assert_type(stmt.value.ty, "返回值")
                self._emit_expr(stmt.value)
            a.jmp(self.return_label)
            return
        if isinstance(stmt, IRExprStmt):
            self._assert_type(stmt.expression.ty, "无返回值调用")
            if stmt.expression.ty is not XType.UNIT:
                self._unsupported("丢弃有返回值的表达式")
            self._emit_call(stmt.expression)  # type: ignore[arg-type]
            return
        self._unsupported(f"语句节点 {type(stmt).__name__}")

    # -- functions and module ----------------------------------------
    def _function_body_layout(self, fn: IRSumFunction | IRFunction) -> tuple[dict[str, int], int]:
        if isinstance(fn, IRFunction):
            slots = 0
            names: list[tuple[str, XType]] = list(zip(fn.parameter_names, fn.parameter_types))
            names += list(fn.locals)
        else:
            # Two named parameters, the register-passed extra arguments, and
            # a small cursor for the caller's stack-argument array.  Its length
            # is supplied at run time in R10, so there is no sixteen-argument
            # ceiling (definition §72: at least two, otherwise resource-bound).
            names = [
                ("a", XType.INT), ("b", XType.INT),
                ("__rest_2", XType.INT), ("__rest_3", XType.INT),
                ("__i", XType.INT), ("__ptr", XType.INT),
                ("__count", XType.INT), ("__acc", XType.INT),
            ]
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
        # Save the four register-passed arguments.  Later arguments remain in
        # the caller-provided stack array and are consumed by a bounded loop
        # below; they are never copied into a fixed-size local-argument table.
        for i in range(4):
            name = f"__rest_{i}" if i >= 2 else ("a" if i == 0 else "b")
            a.mov_mr(RBP, -self.current_locals[name], ARG_REGS[i])
        # Preserve the incoming count (R10) before evaluating the body.
        a.mov_mr(RBP, -self.current_locals["__count"], R10)
        self._emit_expr(fn.expression)
        a.mov_mr(RBP, -self.current_locals["__acc"], RAX)
        for i in range(2, 4):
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
        # Arguments 5..N live above the return address/shadow area.  Walk them
        # until the incoming count is reached; the pointer and runtime index are
        # locals, so helper calls cannot lose them.
        loop = self._fresh("sum.stack.loop")
        done = self._fresh("sum.stack.done")
        a.mov_ri32(R10, 4)
        a.mov_mr(RBP, -self.current_locals["__i"], R10)
        a.lea(R10, RBP, 48)
        a.mov_mr(RBP, -self.current_locals["__ptr"], R10)
        a.label(loop)
        a.mov_rm(R10, RBP, -self.current_locals["__i"])
        a.mov_rm(R11, RBP, -self.current_locals["__count"])
        a.cmp_rr(R10, R11)
        a.jcc("ge", done)
        a.mov_rm(RCX, RBP, -self.current_locals["__acc"])
        a.mov_rm(R10, RBP, -self.current_locals["__ptr"])
        a.mov_rm(RDX, R10, 0)
        a.call("rt_add_int")
        a.mov_mr(RBP, -self.current_locals["__acc"], RAX)
        a.mov_rm(R10, RBP, -self.current_locals["__i"])
        a.inc_r(R10)
        a.mov_mr(RBP, -self.current_locals["__i"], R10)
        a.mov_rm(R10, RBP, -self.current_locals["__ptr"])
        a.mov_ri32(R11, 8)
        a.add_rr(R10, R11)
        a.mov_mr(RBP, -self.current_locals["__ptr"], R10)
        a.jmp(loop)
        a.label(done)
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
        self.loops = []
        self.return_label = self._fresh("return")
        self.frame_size = align_up(self.local_count * 8 + SCRATCH + 32, 16)
        key = fn.symbol if isinstance(fn, IRFunction) and fn.symbol else fn.name
        a.label("fn." + key)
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
            elif local_types.get(name) is XType.LOINT:
                # loint slots hold a pointer to an immutable signed-128 box.
                a.lea_rip(R10, "rt.zero_loint")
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
        self.loops = []

    def _script(self, module: IRModule) -> bytes:
        a = Asm()
        self.a = a
        imports = build_imports()
        self.imports = imports
        self.rdata = bytearray(imports.raw)
        self.rdata_labels = dict(imports.labels)
        # A valid empty string header for zero-initialized str storage.
        self._add_string("rt.empty", "")
        self.loint_literals = {}
        self._add_loint("rt.zero_loint", 0)
        self.strings = {}
        self.functions = {
            (fn.symbol if isinstance(fn, IRFunction) and fn.symbol else fn.name): fn
            for fn in module.functions
        }
        self.globals = {name: i for i, (name, _ty) in enumerate(module.symbols)}
        self.current_locals = None
        self.current_function = None
        self.return_label = None
        self.depth = 0
        self.counter = 0
        self.loops = []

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
            elif ty is XType.LOINT:
                a.lea_rip(R11, "global." + name)
                a.lea_rip(RAX, "rt.zero_loint")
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
