"""Lower the checked X surface to the backend-facing ``xcf-ir/0.2``."""
from __future__ import annotations

from .ast import Program
from .ir import IRModule
from .sema import SemanticModel


def lower(program: Program, model: SemanticModel) -> IRModule:
    return IRModule(
        source=program.source,
        symbols=model.symbols,
        functions=model.functions,
        statements=model.statements,
        mode=program.mode,
    )
