"""Backend contract: consume typed IR only; never import the parser or AST."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..ir import IRModule


@dataclass(frozen=True, slots=True)
class BackendInfo:
    name: str
    artifact_kind: str
    borrowed: tuple[str, ...]
    owned: tuple[str, ...]


class Backend(ABC):
    info: BackendInfo

    @abstractmethod
    def emit(self, module: "IRModule") -> str:
        """Return a text artifact without invoking external tools."""

    @abstractmethod
    def build(self, module: "IRModule", output: str | Path) -> Path:
        """Produce a native artifact for *module* at *output*."""


class EmitOnlyBackend(Backend):
    """Test hook: write emitted text to an arbitrary file extension."""

    def build(self, module: "IRModule", output: str | Path) -> Path:
        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.emit(module), encoding="utf-8", newline="\n")
        return target
