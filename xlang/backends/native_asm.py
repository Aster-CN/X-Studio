"""Small Win64 assembler and PE32+ writer for X's native backend.

This is deliberately a builder, not a general-purpose assembler.  It knows
only the integer instructions emitted by :mod:`xlang.backends.native` and
writes a relocatable-free, console-subsystem PE64 image whose only imports
are Windows system DLLs.  Python is the compiler seed; it is not present in
the produced program.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import struct

RAX, RCX, RDX, RBX, RSP, RBP, RSI, RDI = range(8)
R8, R9, R10, R11, R12, R13, R14, R15 = range(8, 16)
CC = {"o": 0x80, "no": 0x81, "b": 0x82, "ae": 0x83, "e": 0x84, "ne": 0x85,
      "be": 0x86, "a": 0x87, "s": 0x88, "ns": 0x89, "p": 0x8A, "np": 0x8B,
      "l": 0x8C, "ge": 0x8D, "le": 0x8E, "g": 0x8F}


class Asm:
    """x86-64 machine-code emitter with symbolic rel32 fixups."""

    def __init__(self) -> None:
        self.buf = bytearray()
        self.labels: dict[str, int] = {}
        self.fixups: list[tuple[int, str]] = []

    def here(self) -> int:
        return len(self.buf)

    def label(self, name: str) -> None:
        if name in self.labels:
            raise ValueError(f"duplicate code label {name}")
        self.labels[name] = len(self.buf)

    def raw(self, data: bytes | bytearray) -> None:
        self.buf.extend(data)

    def emit(self, *values: int) -> None:
        self.buf.extend(values)

    @staticmethod
    def rex(w: bool = False, r: int = 0, x: int = 0, b: int = 0) -> int | None:
        value = 0x40 | (8 if w else 0) | (4 if r >= 8 else 0) | (2 if x >= 8 else 0) | (1 if b >= 8 else 0)
        return value if value != 0x40 else None

    def _prefix(self, *args: object) -> None:
        value = self.rex(*args)  # type: ignore[arg-type]
        if value is not None:
            self.emit(value)

    def _modrm_reg(self, reg: int, rm: int) -> None:
        self.emit(0xC0 | ((reg & 7) << 3) | (rm & 7))

    def _modrm_disp(self, reg: int, base: int, disp: int) -> None:
        """Emit modrm+sib with a 32-bit displacement. base may be 0..15."""
        self.emit(0x80 | ((reg & 7) << 3) | (base & 7))
        if (base & 7) == 4:
            self.emit(0x24)
        self.emit(*struct.pack("<i", disp))

    # -- moves ---------------------------------------------------------
    def mov_rr(self, dst: int, src: int) -> None:
        self._prefix(True, src, 0, dst)
        self.emit(0x89)
        self._modrm_reg(src, dst)

    def mov_ri(self, reg: int, value: int) -> None:
        self._prefix(True, 0, 0, reg)
        self.emit(0xB8 + (reg & 7))
        self.emit(*struct.pack("<Q", value & 0xFFFFFFFFFFFFFFFF))

    def mov_ri32(self, reg: int, value: int) -> None:
        # 32-bit write zero-extends to 64 bits; no REX.W.
        if reg >= 8:
            self.emit(0x41)
        self.emit(0xB8 + (reg & 7))
        self.emit(*struct.pack("<I", value & 0xFFFFFFFF))

    def mov_rm(self, dst: int, base: int, disp: int = 0) -> None:
        self._prefix(True, dst, 0, base)
        self.emit(0x8B)
        self._modrm_disp(dst, base, disp)

    def mov_mr(self, base: int, disp: int, src: int) -> None:
        self._prefix(True, src, 0, base)
        self.emit(0x89)
        self._modrm_disp(src, base, disp)

    def mov_mi32(self, base: int, disp: int, value: int) -> None:
        self._prefix(True, 0, 0, base)
        self.emit(0xC7)
        self._modrm_disp(0, base, disp)
        self.emit(*struct.pack("<i", value))

    def mov_rm8(self, dst: int, base: int, disp: int = 0) -> None:
        self._prefix(False, dst, 0, base)
        self.emit(0x8A)
        self._modrm_disp(dst, base, disp)

    def mov_mr8(self, base: int, disp: int, src: int) -> None:
        self._prefix(False, src, 0, base)
        self.emit(0x88)
        self._modrm_disp(src, base, disp)

    def movzx_r32_rm8(self, dst: int, base: int, disp: int = 0) -> None:
        self._prefix(False, dst, 0, base)
        self.emit(0x0F, 0xB6)
        self._modrm_disp(dst, base, disp)

    def lea(self, dst: int, base: int, disp: int = 0) -> None:
        self._prefix(True, dst, 0, base)
        self.emit(0x8D)
        self._modrm_disp(dst, base, disp)

    def lea_rip(self, dst: int, target: str) -> None:
        self._prefix(True, dst)
        self.emit(0x8D, ((dst & 7) << 3) | 5)
        self.fixups.append((len(self.buf), target))
        self.emit(0, 0, 0, 0)

    def mov_rip(self, dst: int, target: str) -> None:
        self._prefix(True, dst)
        self.emit(0x8B, ((dst & 7) << 3) | 5)
        self.fixups.append((len(self.buf), target))
        self.emit(0, 0, 0, 0)

    # -- stack / control ----------------------------------------------
    def push_r(self, reg: int) -> None:
        if reg >= 8:
            self.emit(0x41)
        self.emit(0x50 + (reg & 7))

    def pop_r(self, reg: int) -> None:
        if reg >= 8:
            self.emit(0x41)
        self.emit(0x58 + (reg & 7))

    def sub_rsp(self, amount: int) -> None:
        self.emit(0x48, 0x81, 0xEC, *struct.pack("<I", amount))

    def add_rsp(self, amount: int) -> None:
        self.emit(0x48, 0x81, 0xC4, *struct.pack("<I", amount))

    def push_imm32(self, value: int) -> None:
        self.emit(0x68, *struct.pack("<i", value))

    def leave(self) -> None:
        self.emit(0xC9)

    def ret(self) -> None:
        self.emit(0xC3)

    def call(self, target: str) -> None:
        self.emit(0xE8)
        self.fixups.append((len(self.buf), target))
        self.emit(0, 0, 0, 0)

    def call_rip(self, target: str) -> None:
        self.emit(0xFF, 0x15)
        self.fixups.append((len(self.buf), target))
        self.emit(0, 0, 0, 0)

    def jmp(self, target: str) -> None:
        self.emit(0xE9)
        self.fixups.append((len(self.buf), target))
        self.emit(0, 0, 0, 0)

    def jcc(self, cond: str, target: str) -> None:
        self.emit(0x0F, 0x80 + (CC[cond] - 0x80))
        self.fixups.append((len(self.buf), target))
        self.emit(0, 0, 0, 0)

    def setcc_al(self, cond: str) -> None:
        self.emit(0x0F, 0x90 + (CC[cond] - 0x80), 0xC0)

    def movzx_eax_al(self) -> None:
        self.emit(0x0F, 0xB6, 0xC0)

    # -- integer arithmetic -------------------------------------------
    def _alu_rr(self, opcode: int, dst: int, src: int) -> None:
        self._prefix(True, src, 0, dst)
        self.emit(opcode)
        self._modrm_reg(src, dst)

    def add_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x01, dst, src)

    def sub_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x29, dst, src)

    def adc_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x11, dst, src)

    def sbb_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x19, dst, src)

    def and_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x21, dst, src)

    def or_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x09, dst, src)

    def xor_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x31, dst, src)

    def cmp_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x39, dst, src)

    def test_rr(self, dst: int, src: int) -> None:
        self._alu_rr(0x85, dst, src)

    def imul_rr(self, dst: int, src: int) -> None:
        self._prefix(True, dst, 0, src)
        self.emit(0x0F, 0xAF)
        self._modrm_reg(dst, src)

    def _group_r(self, ext: int, reg: int) -> None:
        self._prefix(True, 0, 0, reg)
        self.emit(0xF7)
        self._modrm_reg(ext, reg)

    def neg_r(self, reg: int) -> None:
        self._group_r(3, reg)

    def idiv_r(self, reg: int) -> None:
        self._group_r(7, reg)

    def div_r(self, reg: int) -> None:
        self._group_r(6, reg)

    def mul_r(self, reg: int) -> None:
        """Unsigned RDX:RAX = RAX * reg, without a ModRM memory operand."""
        self._group_r(4, reg)

    def mov_al_imm(self, value: int) -> None:
        self.emit(0xB0, value & 0xFF)

    def cqo(self) -> None:
        self.emit(0x48, 0x99)

    def inc_r(self, reg: int) -> None:
        self._prefix(True, 0, 0, reg)
        self.emit(0xFF)
        self._modrm_reg(0, reg)

    def dec_r(self, reg: int) -> None:
        self._prefix(True, 0, 0, reg)
        self.emit(0xFF)
        self._modrm_reg(1, reg)

    def _shift_imm(self, ext: int, reg: int, amount: int) -> None:
        self._prefix(True, 0, 0, reg)
        self.emit(0xC1)
        self._modrm_reg(ext, reg)
        self.emit(amount & 0xFF)

    def shl_imm(self, reg: int, amount: int) -> None:
        self._shift_imm(4, reg, amount)

    def sar_imm(self, reg: int, amount: int) -> None:
        self._shift_imm(7, reg, amount)

    def shr_imm(self, reg: int, amount: int) -> None:
        self._shift_imm(5, reg, amount)

    def _shift_cl(self, ext: int, reg: int) -> None:
        self._prefix(True, 0, 0, reg)
        self.emit(0xD3)
        self._modrm_reg(ext, reg)

    def shl_cl(self, reg: int) -> None:
        """Shift ``reg`` left by CL (the low byte of RCX)."""
        self._shift_cl(4, reg)

    def shr_cl(self, reg: int) -> None:
        """Logical right shift of ``reg`` by CL."""
        self._shift_cl(5, reg)

    def link(self, code_rva: int, external: dict[str, int]) -> bytes:
        data = bytearray(self.buf)
        for pos, name in self.fixups:
            if name in self.labels:
                target = code_rva + self.labels[name]
            elif name in external:
                target = external[name]
            else:
                raise KeyError(f"unresolved native symbol {name}")
            rel = target - (code_rva + pos + 4)
            if not -(2**31) <= rel < 2**31:
                raise ValueError(f"rel32 out of range for {name}")
            data[pos:pos + 4] = struct.pack("<i", rel)
        return bytes(data)


KERNEL32 = (
    ("ExitProcess", 0x0001),
    ("GetStdHandle", 0x0002),
    ("MultiByteToWideChar", 0x0003),
    ("WriteFile", 0x0004),
    ("ReadFile", 0x0005),
    ("GetLastError", 0x0006),
    ("CreateFileW", 0x0007),
    ("GetFileSizeEx", 0x0008),
    ("CloseHandle", 0x0009),
)
USER32 = (("MessageBoxW", 0x0001),)


@dataclass
class ImportTable:
    raw: bytearray
    labels: dict[str, int]
    size: int
    iat_rva: int
    iat_size: int


def build_imports(iat_placeholder_base: int = 0) -> ImportTable:
    """Build Import Directory at offset 0; returns labels relative to .rdata.

    The descriptor table has a mandatory all-zero terminator.  All ILTs are
    contiguous, followed by all contiguous IATs, so the IAT data directory is
    an exact contiguous range over the import-address slots (including their
    zero terminators), never over an intervening ILT.
    """
    dlls = [("KERNEL32.dll", KERNEL32), ("USER32.dll", USER32)]
    raw = bytearray()
    raw.extend(bytes(20 * (len(dlls) + 1)))     # real descriptors + null terminator
    entries: list[dict[str, object]] = []
    # Stage 1: all Import Lookup Tables (the IAT directory must not cover these).
    for dll, funcs in dlls:
        while len(raw) % 8:
            raw.append(0)
        ilt = len(raw)
        raw.extend(bytes(8 * (len(funcs) + 1)))
        entries.append({"dll": dll, "funcs": funcs, "ilt": ilt, "iat": 0})
    # Stage 2: all Import Address Tables, written as one contiguous run.
    for item in entries:
        funcs = item["funcs"]  # type: ignore[assignment]
        while len(raw) % 8:
            raw.append(0)
        iat = len(raw)
        raw.extend(bytes(8 * (len(funcs) + 1)))
        item["iat"] = iat
    first_iat = min(int(item["iat"]) for item in entries)
    last_iat_end = max(int(item["iat"]) + 8 * (len(item["funcs"]) + 1)  # type: ignore[arg-type]
                       for item in entries)
    # Names and hint/name records.
    name_rvas: list[int] = []
    for item in entries:
        while len(raw) % 2:
            raw.append(0)
        name_rvas.append(len(raw))
        raw.extend(str(item["dll"]).encode("ascii") + b"\x00")
    labels: dict[str, int] = {}
    for d, item in zip(name_rvas, entries):
        funcs = item["funcs"]  # type: ignore[assignment]
        ilt, iat = int(item["ilt"]), int(item["iat"])
        for j, (fn, hint) in enumerate(funcs):
            while len(raw) % 2:
                raw.append(0)
            hn = len(raw)
            raw.extend(struct.pack("<H", hint) + fn.encode("ascii") + b"\x00")
            raw[ilt + j * 8:ilt + j * 8 + 8] = struct.pack("<Q", iat_placeholder_base + hn)
            raw[iat + j * 8:iat + j * 8 + 8] = struct.pack("<Q", iat_placeholder_base + hn)
            labels["iat." + fn] = iat + j * 8
        # descriptor OriginalFirstThunk, TimeDateStamp, ForwarderChain, Name, FirstThunk
        off = entries.index(item) * 20
        raw[off:off + 20] = struct.pack("<IIIII", iat_placeholder_base + ilt, 0, 0,
                                        iat_placeholder_base + d, iat_placeholder_base + iat)
    # Patch hint/name addresses once the final section RVA is supplied.
    result = ImportTable(raw, labels, len(raw), first_iat, 0)
    result.iat_size = last_iat_end - first_iat
    return result


def finalize_imports(table: ImportTable, rdata_rva: int) -> bytes:
    raw = bytearray(table.raw)
    # Rebasing: replace temporary offsets with actual RVAs.
    # Every occurrence is an 8-byte value pointing to an offset below len(raw).
    # Rather than pattern matching, rebuild the table with the known base.
    dlls = [("KERNEL32.dll", KERNEL32), ("USER32.dll", USER32)]
    # Reconstruct by re-running the deterministic builder with base 0, then
    # explicitly adding the section RVA to each known pointer field.
    for i in range(0, 20 * len(dlls), 20):
        vals = list(struct.unpack_from("<IIIII", raw, i))
        vals[0] += rdata_rva; vals[3] += rdata_rva; vals[4] += rdata_rva
        struct.pack_into("<IIIII", raw, i, *vals)
    # Offsets of arrays are deterministic and mirror build_imports exactly:
    # descriptor terminator, all ILTs, then all contiguous IATs.
    pos = 20 * (len(dlls) + 1)
    ilts: list[int] = []
    for dll, funcs in dlls:
        while pos % 8:
            pos += 1
        ilts.append(pos)
        pos += 8 * (len(funcs) + 1)
    for (dll, funcs), ilt in zip(dlls, ilts):
        while pos % 8:
            pos += 1
        iat = pos
        pos += 8 * (len(funcs) + 1)
        for j in range(len(funcs)):
            for base in (ilt, iat):
                value = struct.unpack_from("<Q", raw, base + j * 8)[0]
                if value:
                    struct.pack_into("<Q", raw, base + j * 8, value + rdata_rva)
        # Names lie after all ILT/IAT blocks; zero terminators stay untouched.
    return bytes(raw)


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) // alignment * alignment


@dataclass
class Section:
    name: str
    rva: int
    data: bytes
    virtual_size: int
    raw_pointer: int
    characteristics: int


def write_pe(path: Path, code: bytes, rdata: bytes, data_size: int,
             entry_offset: int, import_rva: int, import_size: int,
             iat_rva: int, iat_size: int, console: bool = True) -> None:
    """Write a two/three-section PE32+ with no relocations and no cookie."""
    file_alignment = 0x200
    section_alignment = 0x1000
    headers_raw = align_up(4 + 20 + 240 + 40 * 3, file_alignment)
    text_rva = section_alignment
    rdata_rva = align_up(text_rva + len(code), section_alignment)
    data_rva = align_up(rdata_rva + len(rdata), section_alignment)
    text_raw = headers_raw
    rdata_raw = align_up(text_raw + len(code), file_alignment)
    data_raw = align_up(rdata_raw + len(rdata), file_alignment)
    data_raw_size = file_alignment
    file_size = data_raw + data_raw_size
    image_size = align_up(data_rva + data_size, section_alignment)
    text_section = Section(".text", text_rva, code, len(code), text_raw, 0x60000020)
    rdata_section = Section(".rdata", rdata_rva, rdata, len(rdata), rdata_raw, 0xC0000040)
    data_section = Section(".data", data_rva, bytes(data_raw_size), data_size, data_raw, 0xC0000040)

    image = bytearray(file_size)
    image[0:2] = b"MZ"
    struct.pack_into("<I", image, 0x3C, 0x80)
    image[0x80:0x84] = b"PE\x00\x00"
    struct.pack_into("<HHIIIHH", image, 0x84, 0x8664, 3, 0, 0, 0, 240, 0x0022)
    opt = 0x98
    # name, value, fmt, offset
    struct.pack_into("<HBBIIIII", image, opt, 0x20B, 14, 0,
                     align_up(len(code), file_alignment),
                     align_up(len(rdata), file_alignment) + data_raw_size,
                     data_size, text_rva + entry_offset, text_rva)
    struct.pack_into("<QIIHHHHHHIIIIHHQQQQII", image, opt + 24, 0x140000000,
                     section_alignment, file_alignment, 6, 0, 0, 0, 6, 0, 0,
                     image_size, headers_raw, 0, 3 if console else 2, 0x8100,
                     0x100000, 0x1000, 0x100000, 0x1000, 0, 16)
    # Data directories start at optional header offset 112.
    struct.pack_into("<II", image, opt + 112 + 8, import_rva, import_size)
    struct.pack_into("<II", image, opt + 112 + 12 * 8, iat_rva, iat_size)

    sh = opt + 240
    for i, section in enumerate((text_section, rdata_section, data_section)):
        off = sh + i * 40
        name = section.name.encode("ascii")[:8].ljust(8, b"\x00")
        image[off:off + 8] = name
        struct.pack_into("<IIIIIIHHI", image, off + 8,
                         section.virtual_size, section.rva, align_up(len(section.data), file_alignment) if i < 2 else file_alignment,
                         section.raw_pointer, 0, 0, 0, 0, section.characteristics)
    image[text_raw:text_raw + len(code)] = code
    image[rdata_raw:rdata_raw + len(rdata)] = rdata
    # data section bytes are zero (uninitialized globals and the string arena)
    Path(path).write_bytes(image)
