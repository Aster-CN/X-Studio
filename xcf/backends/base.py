"""Backend extension boundary.

A backend consumes only an IRModule.  The current C++ backend borrows g++ for
code generation/linking; a future self-hosted backend implements the same
contract without touching lexer/parser/analyzer/lowering.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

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
    def emit(self, module: IRModule) -> str:
        """Return a text artifact without invoking external tools."""

    @abstractmethod
    def build(self, module: IRModule, output: str | Path) -> Path:
        """Produce a native executable for *module* at *output*."""

    def prepare(self, module: IRModule) -> None:
        """Optional capability check, run by the driver before emit/build."""


class EmitOnlyBackend(Backend):
    """Convenience base for alternate/inspection backends used in tests."""

    def build(self, module: IRModule, output: str | Path) -> Path:
        from pathlib import Path

        target = Path(output)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.emit(module), encoding="utf-8", newline="\n")
        return target
