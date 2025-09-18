from dataclasses import dataclass
from typing import List

@dataclass
class Operation:
    name: str
    latency: int

class FunctionalUnit:
    def __init__(self, name: str, operations: List[Operation], slots: int, pipelined: bool = True):
        self.name = name
        self.operations = operations
        self.slots = slots
        self.issue = 1
        self.currently_executing = 0
        self.pipelined = pipelined

AVAILABLE_OPERATIONS = [
    Operation(name="FADD", latency=2),
    Operation(name="FSUB", latency=2),
    Operation(name="FMUL", latency=10),
    Operation(name="FDIV", latency=40),
    Operation(name="FL", latency=2),
    Operation(name="FS", latency=2)
]

FUNCTIONAL_UNITS = [
    FunctionalUnit(name="Add", operations=[AVAILABLE_OPERATIONS[0], AVAILABLE_OPERATIONS[1]], slots=3, pipelined=True),   # FADD: FADD, FSUB
    FunctionalUnit(name="Mul", operations=[AVAILABLE_OPERATIONS[2], AVAILABLE_OPERATIONS[3]], slots=2, pipelined=True),   # FMUL: FMUL, FDIV
    FunctionalUnit(name="Load", operations=[AVAILABLE_OPERATIONS[4]], slots=3, pipelined=True),                           # FL: FL
    FunctionalUnit(name="Store", operations=[AVAILABLE_OPERATIONS[5]], slots=3, pipelined=True)                           # FS: FS
]

NUM_INT_REGISTERS = 32
NUM_FLOAT_REGISTERS = 16
