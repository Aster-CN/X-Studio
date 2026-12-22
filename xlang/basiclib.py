"""X-0.1.3 experimental basic-library loader (astdio.xh only).

The .xh shipped with this preview is a declarative descriptor, not a native
binary and not a claim that all astdio definitions are implemented.  It is
loaded by the X front end.  Members backed by the current compiler are named
in the manifest; all other first-hand names remain unimplemented.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from xcf.diagnostics import SourceSpan, error

from .modes import header_spans

LIBRARY_DIR = Path(__file__).resolve().parents[1] / "lib"
DEFAULT_LIBRARY = "astdio.xh"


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
    path = LIBRARY_DIR / name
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
            try:
                load_library(name)
            except ValueError as exc:
                raise error("XV1013", str(exc), SourceSpan(source, span.line, 1)) from exc
            if name not in names:
                names.append(name)
    if DEFAULT_LIBRARY not in names:
        names.insert(0, DEFAULT_LIBRARY)
    return tuple(names)
