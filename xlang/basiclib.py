"""X-0.1.3 experimental basic-library loader (astdio.xh only).

``astdio.xh`` is now an ordinary X source library containing the public
``scunif`` and ``ifinput`` wrappers.  Its machine-readable contract lives in
``astdio.contract.json``.  The remaining entries are still compiler/backend
surfaces, not a complete independent standard library.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from xcf.diagnostics import SourceSpan, error

from .modes import header_spans

LIBRARY_DIR = Path(__file__).resolve().parents[1] / "lib"
DEFAULT_LIBRARY = "astdio.xh"
ASTDIO_SOURCE_PATH = LIBRARY_DIR / DEFAULT_LIBRARY
ASTDIO_CONTRACT_PATH = LIBRARY_DIR / "astdio.contract.json"
SOURCE_LIBRARY_NAMES = frozenset({"xdif.xh", "xalg.xh", "xlkf.xh"})
SOURCE_LIBRARY_MAX_BYTES = 2 * 1024 * 1024
# Explicit dependencies are ordered only when both libraries are requested.
# They are never loaded implicitly: a caller must still name both in its header.
SOURCE_LIBRARY_DEPENDENCIES = {
    "xdif.xh": (),
    "xalg.xh": ("xdif.xh",),
}
# Development-header umbrellas are the one deliberate exception to explicit
# dependency selection: naming one expands to its allow-listed source libs.
# The manifest in lib/xlkf.xh carries the same names for human readers; tests
# keep that declaration and this table in sync.  An umbrella contributes no
# code itself and is never emitted as a source library for the Parser.
SOURCE_LIBRARY_UMBRELLAS = {
    "xlkf.xh": ("xdif.xh", "xalg.xh"),
}


def ordered_source_libraries(names: tuple[str, ...]) -> tuple[str, ...]:
    """Return the concrete source libraries selected by requested names.

    Ordinary libraries keep the explicit-selection rule: a dependency is
    ordered only when the caller also names it.  The registered development
    umbrella, by contrast, expands to its declared children and is omitted
    from the result because it has no function bodies of its own.
    """
    requested = set(names)
    umbrella_children = {
        dependency
        for name in names
        for dependency in SOURCE_LIBRARY_UMBRELLAS.get(name, ())
    }
    emitted: list[str] = []
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name not in SOURCE_LIBRARY_NAMES or name in emitted:
            return
        if name in visiting:
            raise ValueError(f"X 源库存在循环依赖：{name}")
        visiting.add(name)
        umbrella = SOURCE_LIBRARY_UMBRELLAS.get(name)
        if umbrella is not None:
            # Umbrella children are selected by the umbrella itself.  The
            # table is allow-listed and acyclic; visit still guards repeats
            # and accidental future cycles.
            for dependency in umbrella:
                visit(dependency)
        else:
            for dependency in SOURCE_LIBRARY_DEPENDENCIES.get(name, ()):
                if dependency in requested or dependency in umbrella_children or dependency in emitted:
                    visit(dependency)
        visiting.remove(name)
        if umbrella is None:
            emitted.append(name)

    for name in names:
        visit(name)
    return tuple(emitted)


@dataclass(frozen=True, slots=True)
class BasicLibrary:
    name: str
    generation: str
    # Verified against both backends.  This is the availability claim used
    # for the default native-x64 build in X Studio.
    exports: tuple[str, ...]
    # Additional surfaces implemented only by the explicit cpp diagnostic
    # backend.  They are not silently provided by the default backend.
    cpp_backend_exports: tuple[str, ...]
    declared_only: tuple[str, ...]
    path: Path


def load_library(name: str) -> BasicLibrary:
    if name != DEFAULT_LIBRARY:
        raise ValueError(f"未实装或未登记的 X 库：{name}")
    # Keep ``path`` pointing at the JSON contract read by validators such as
    # tools/audit_astdio.py.  The public .xh is a separate, parseable X source.
    path = ASTDIO_CONTRACT_PATH
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"无法装载基本库 {name}：{exc}") from exc
    if raw.get("name") != name or raw.get("generation") != "X-0.1.3":
        raise ValueError(f"基本库描述 {name} 的格式或语法代不符")
    return BasicLibrary(
        name,
        raw["generation"],
        tuple(raw["exports"]),
        tuple(raw["cpp_backend_exports"]),
        tuple(raw["declared_only"]),
        path,
    )


def read_astdio_source() -> tuple[Path, str]:
    """Read the default library's X source without making it an optional import.

    The parser loads only the wrappers actually called by the program.  This
    keeps the default prelude out of unrelated modules and makes the source
    dependency explicit without claiming that the remaining keyword/type/
    printif surfaces have left the compiler.
    """
    path = ASTDIO_SOURCE_PATH
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"无法读取基本库源码 {DEFAULT_LIBRARY}：{exc}") from exc
    if len(raw) > SOURCE_LIBRARY_MAX_BYTES:
        raise ValueError(
            f"基本库源码 {DEFAULT_LIBRARY} 超过 {SOURCE_LIBRARY_MAX_BYTES} 字节的初版上限"
        )
    try:
        return path, raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"基本库源码 {DEFAULT_LIBRARY} 必须是 UTF-8：{exc}") from exc


def read_source_library(name: str) -> tuple[Path, str]:
    """Read an experimental X-source library named explicitly by an X header.

    Unlike the JSON astdio descriptor, concrete source libraries contain
    ordinary X ``dif`` definitions that the normal front end parses and the
    selected backend compiles.  ``xlkf.xh`` is an allow-listed development
    umbrella: its header names child libraries and contributes no code of its
    own.  Only allow-listed names under ``lib/`` can be read; this is not a
    general module search path or a package manager.
    """
    if name not in SOURCE_LIBRARY_NAMES:
        raise ValueError(f"未登记的 X 源库：{name}")
    path = LIBRARY_DIR / name
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ValueError(f"无法读取 X 源库 {name}：{exc}") from exc
    if len(raw) > SOURCE_LIBRARY_MAX_BYTES:
        raise ValueError(f"X 源库 {name} 超过 {SOURCE_LIBRARY_MAX_BYTES} 字节的初版上限")
    try:
        return path, raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"X 源库 {name} 必须是 UTF-8：{exc}") from exc


def resolve_libraries(text: str, source: str = "<memory>") -> tuple[str, ...]:
    """Validate X headers and return ordered libraries actually loaded.

    Empty X headers select the default astdio.xh.  Any other requested file
    must be named explicitly and be registered; C headers are rejected.
    Headless sources also use the default basic library.
    """
    # Keep BOM when normalizing newlines: header_spans deliberately returns
    # original editor-text offsets, including the BOM prefix.
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    spans = header_spans(text)
    names: list[str] = []
    for span in spans:
        if span.kind == "include":
            line_start = normalized.rfind("\n", 0, span.start) + 1
            column = span.start - line_start + 1
            if line_start == 0 and normalized.startswith("\ufeff"):
                column -= 1  # a UTF-8 BOM is not a visible source column
            raise error(
                "XV1010",
                "X-0.1.3 不再允许用 C 头 #include 编译 X 语言；"
                "请改用 #xiflook<>，或把 C 代码保存为 .c 文件",
                SourceSpan(source, span.line, max(1, column)),
            )
        raw = normalized[span.start:span.end]
        inner = raw[raw.index("<") + 1:raw.rindex(">")].strip()
        if not inner:
            requested = [DEFAULT_LIBRARY]
        else:
            requested = [p for p in inner.replace("，", ",").replace("；", ";").replace(";", ",").split(",") if p.strip()]
            if not requested or any(not p.strip().endswith(".xh") for p in requested):
                raise error(
                    "XV1011", "X 库头必须填写明确的 .xh 文件名；仅空 X 头默认 astdio.xh",
                    SourceSpan(source, span.line, 1),
                )
            requested = [p.strip() for p in requested]
        for name in requested:
            if name in SOURCE_LIBRARY_NAMES:
                try:
                    read_source_library(name)
                except ValueError as exc:
                    raise error("XV1013", str(exc), SourceSpan(source, span.line, 1)) from exc
            else:
                try:
                    load_library(name)
                    if name == DEFAULT_LIBRARY:
                        read_astdio_source()
                except ValueError as exc:
                    raise error("XV1013", str(exc), SourceSpan(source, span.line, 1)) from exc
            if name not in names:
                names.append(name)
    if DEFAULT_LIBRARY not in names:
        names.insert(0, DEFAULT_LIBRARY)
    return tuple(names)
