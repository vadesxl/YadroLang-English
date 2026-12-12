"""Compatibility entry point for the v2.1 type checker."""

from src.typesound import SoundTypeChecker
from src.typesys import BOOL, I64, STRING, UNKNOWN, TypeCheckError

__all__ = ["BOOL", "I64", "STRING", "UNKNOWN", "TypeCheckError", "TypeChecker"]


class TypeChecker(SoundTypeChecker):
    def __init__(self, sources, sinks, sanitizers):
        super().__init__(set(sources) | set(sinks) | set(sanitizers) | {"print"})

    def check(self, program):
        super().check(program)
        self.functions = {function.name: function for function in program.functions}
        self.params = {name: sig["params"] for name, sig in self.signatures.items()}
        self.returns = {name: sig["return"] for name, sig in self.signatures.items()}
        return self
