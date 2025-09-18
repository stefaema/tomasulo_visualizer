from backend.config import AVAILABLE_OPERATIONS, FUNCTIONAL_UNITS

def opcode_to_symbol(opcode):
    opcode_map = {
        "FADD": "+",
        "FSUB": "-",
        "FMUL": "*",
        "FDIV": "/"
    }
    return opcode_map.get(opcode, "?")

# Build opcode -> latency mapping from config
FLOAT_OPCODES = {op.name: op.latency for op in AVAILABLE_OPERATIONS}

def is_valid_float_opcode(opcode):
    return opcode in FLOAT_OPCODES

def get_opcode_latency(opcode):
    return FLOAT_OPCODES.get(opcode)

def get_functional_unit_for_opcode(opcode):
    """Return the FunctionalUnit instance that supports the given opcode."""
    for fu in FUNCTIONAL_UNITS:
        if any(op.name == opcode for op in fu.operations):
            return fu
    return None

def detect_instr_type(opcode, result_reg, operand_regs, immediate_value):
    # Detect type based on opcode and argument pattern
    if opcode in ("FL",) and immediate_value is not None and len(operand_regs) == 1:
        return "load"
    elif opcode in ("FS",) and immediate_value is not None and len(operand_regs) == 1:
        return "store"
    elif result_reg and len(operand_regs) == 2:
        return "arithmetic"
    return "unknown"

class Instruction:
    next_id = 0  # Class variable for assigning unique IDs

    def __init__(self, opcode, result_reg, operand_regs, immediate_value=None):
        if not is_valid_float_opcode(opcode):
            raise ValueError(f"Invalid float opcode: {opcode}")
        self.id = Instruction.next_id
        Instruction.next_id += 1

        self.opcode = opcode
        self.latency = get_opcode_latency(opcode)
        self.result_reg = result_reg
        self.operand_regs = operand_regs
        self.immediate_value = int(immediate_value) if immediate_value is not None else None

        self.instr_type = detect_instr_type(opcode, result_reg, operand_regs, immediate_value)

        self.issue_cycle = None
        self.exec_start_cycle = None
        self.exec_end_cycle = None
        self.write_back_cycle = None

    def __repr__(self):
        return f"[ID {self.id}] {self}"

    def __str__(self):
        return self.to_str(mode="raw")

    def to_str(self, mode="raw"):
        if mode == "raw":
            if self.immediate_value is not None:
                return f"{self.opcode} {self.result_reg}, {self.immediate_value}[{', '.join(self.operand_regs)}]"
            else:
                return f"{self.opcode} {self.result_reg}, " + ", ".join(self.operand_regs)
        elif mode == "pretty":
            if self.instr_type == "arithmetic":
                symbol = opcode_to_symbol(self.opcode)
                return f"{self.result_reg} ← {self.operand_regs[0]} {symbol} {self.operand_regs[1]}"
            elif self.instr_type == "load":
                return f"{self.result_reg} ← Mem[{', '.join(self.operand_regs)} + {self.immediate_value}]"
            elif self.instr_type == "store":
                return f"Mem[{', '.join(self.operand_regs)} + {self.immediate_value}] ← {self.result_reg}"
            else:
                return f"{self.opcode} {self.result_reg}, " + ", ".join(self.operand_regs)
        else:
            raise ValueError("Unknown mode for to_str")

    def to_dict(self):
        return {
            "id": self.id,
            "raw": self.to_str(mode="raw"),
            "opcode": self.opcode,
            "latency": self.latency,
            "result_reg": self.result_reg,
            "operand_regs": self.operand_regs,
            "immediate_value": self.immediate_value,
            "instr_type": self.instr_type,
            "issue_cycle": self.issue_cycle,
            "exec_start_cycle": self.exec_start_cycle,
            "exec_end_cycle": self.exec_end_cycle,
            "write_back_cycle": self.write_back_cycle
        }

if __name__ == "__main__":
    # Example arithmetic instruction
    alu_instr = Instruction("FADD", "R1", ["R2", "R3"])
    # Example load instruction
    load_instr = Instruction("FL", "R4", ["R5"], immediate_value="100")
    # Example store instruction
    store_instr = Instruction("FS", "R6", ["R7"], immediate_value="200")

    # Print instructions in raw and pretty modes
    print(alu_instr.to_str(mode="raw"))
    print(alu_instr.to_str(mode="pretty"))
    print(alu_instr.instr_type)
    print("---")
    print(load_instr.to_str(mode="raw"))
    print(load_instr.to_str(mode="pretty"))
    print(load_instr.instr_type)
    print("---")
    print(store_instr.to_str(mode="raw"))
    print(store_instr.to_str(mode="pretty"))
    print(store_instr.instr_type)
