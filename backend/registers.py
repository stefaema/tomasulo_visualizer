from backend.config import NUM_FLOAT_REGISTERS, NUM_INT_REGISTERS

REGISTERS = {}

for i in range(NUM_FLOAT_REGISTERS):
    REGISTERS[f"F{i}"] = {"qi": None, "value": 0.0}

for i in range(NUM_INT_REGISTERS):
    REGISTERS[f"R{i}"] = {"qi": None, "value": 0.0}


