"""Verified LLVM backend using the versioned native ABI."""

from src import codegen_verified as _backend
from src.abi import symbol
from src.ethics_v21 import DEFAULT_POLICY
from src.typesound import SoundTypeChecker

CodegenError = _backend.CodegenError


class Codegen(_backend.Codegen):
    def __init__(self, policy=DEFAULT_POLICY):
        super().__init__(symbol_mangler=symbol)
        self.policy = policy

    def generate(self, program):
        SoundTypeChecker(self.policy.arity).check(program)
        return super().generate(program)
