import dearpygui.dearpygui as dpg
from backend.tomasulo import TomasuloSimulator
from backend.instructions import Instruction
from backend.config import FUNCTIONAL_UNITS, AVAILABLE_OPERATIONS, NUM_INT_REGISTERS, NUM_FLOAT_REGISTERS
from backend.registers import REGISTERS
from gui.layout.table_utils import Table, TableRow, build_table

def build_simulator():
    simulator = TomasuloSimulator()
    instructions = [
        Instruction("FL", "F6", ["R2"], immediate_value=34),
        Instruction("FL", "F2", ["R3"], immediate_value=45),
        Instruction("FMUL", "F0", ["F2", "F4"]),
        Instruction("FSUB", "F8", ["F6", "F2"]),
        Instruction("FDIV", "F10", ["F0", "F6"]),
        Instruction("FADD", "F6", ["F8", "F2"]),
    ]

    for instr in instructions:
        simulator.add_instruction(instr)

    return simulator
  
def update_ui(state):
    dpg.set_value("cycle_text", f"Cycle: {state['cycle']}")

    # Update Instruction Table
    for i, instr in enumerate(state["instruction_queue"]):
        dpg.set_value(f"instruction_table_row{i}_col0", instr["id"])
        dpg.set_value(f"instruction_table_row{i}_col1", instr["raw"])
        dpg.set_value(f"instruction_table_row{i}_col2", instr["issue_cycle"] if instr["issue_cycle"] is not None else "")
        dpg.set_value(f"instruction_table_row{i}_col3", instr["exec_start_cycle"] if instr["exec_start_cycle"] is not None else "")
        dpg.set_value(f"instruction_table_row{i}_col4", instr["exec_end_cycle"] if instr["exec_end_cycle"] is not None else "")
        dpg.set_value(f"instruction_table_row{i}_col5", instr["write_back_cycle"] if instr["write_back_cycle"] is not None else "")

    # Update Register Tables
    for i in range(NUM_INT_REGISTERS):
        reg = REGISTERS[f"R{i}"]
        dpg.set_value(f"int_register_table_row{i}_col1", reg["qi"] if reg["qi"] is not None else "")
        dpg.set_value(f"int_register_table_row{i}_col2", f"{reg['value']:.2f}")

    for i in range(NUM_FLOAT_REGISTERS):
        reg = REGISTERS[f"F{i}"]
        dpg.set_value(f"float_register_table_row{i}_col1", reg["qi"] if reg["qi"] is not None else "")
        dpg.set_value(f"float_register_table_row{i}_col2", f"{reg['value']:.2f}")

    # Update Reservation Stations
    res_stations = state["reservation_stations"]
    
    # Load Buffers
    for i, entry in enumerate(res_stations.get("Load", [])):
        dpg.set_value(f"load_res_station_table_row{i}_col0", entry["name"])
        dpg.set_value(f"load_res_station_table_row{i}_col1", "Yes" if entry["busy"] else "No")
        dpg.set_value(f"load_res_station_table_row{i}_col2", "Yes" if entry["is_executing"] else "No")
        dpg.set_value(f"load_res_station_table_row{i}_col3", entry["base_Qi"] if entry["base_Qi"] is not None else "")
        dpg.set_value(f"load_res_station_table_row{i}_col4", f"{entry['base_Vi']:.2f}" if entry["base_Vi"] is not None else "")
        dpg.set_value(f"load_res_station_table_row{i}_col5", entry["offset"] if entry["offset"] is not None else "")
        dpg.set_value(f"load_res_station_table_row{i}_col6", f"{entry['effective_address']}" if entry["effective_address"] is not None else "")
        dpg.set_value(f"load_res_station_table_row{i}_col7", entry["execution_ends_at"] if entry["execution_ends_at"] is not None else "")
        dpg.set_value(f"load_res_station_table_row{i}_col8", entry["instr_id"] if entry["instr_id"] is not None else "")

    # Store Buffers
    for i, entry in enumerate(res_stations.get("Store", [])):
        dpg.set_value(f"store_res_station_table_row{i}_col0", entry["name"])
        dpg.set_value(f"store_res_station_table_row{i}_col1", "Yes" if entry["busy"] else "No")
        dpg.set_value(f"store_res_station_table_row{i}_col2", "Yes" if entry["is_executing"] else "No")
        dpg.set_value(f"store_res_station_table_row{i}_col3", entry["base_Qi"] if entry["base_Qi"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col4", f"{entry['base_Vi']:.2f}" if entry["base_Vi"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col5", entry["offset"] if entry["offset"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col6", entry["data_Qj"] if entry["data_Qj"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col7", f"{entry['data_Vj']:.2f}" if entry["data_Vj"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col8", f"{entry['effective_address']}" if entry["effective_address"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col9", entry["execution_ends_at"] if entry["execution_ends_at"] is not None else "")
        dpg.set_value(f"store_res_station_table_row{i}_col10", entry["instr_id"] if entry["instr_id"] is not None else "")

    # Arithmetic Units
    arith_entries = res_stations.get("Add", []) + res_stations.get("Mul", [])
    for i, entry in enumerate(arith_entries):
        dpg.set_value(f"arith_res_station_table_row{i}_col0", entry["name"])
        dpg.set_value(f"arith_res_station_table_row{i}_col1", entry["op"] if entry["op"] is not None else "")
        dpg.set_value(f"arith_res_station_table_row{i}_col2", "Yes" if entry["busy"] else "No")
        dpg.set_value(f"arith_res_station_table_row{i}_col3", "Yes" if entry["is_executing"] else "No")
        dpg.set_value(f"arith_res_station_table_row{i}_col4", entry["param_Qj"] if entry["param_Qj"] is not None else "")
        dpg.set_value(f"arith_res_station_table_row{i}_col5", f"{entry['param_Vj']:.2f}" if entry["param_Vj"] is not None else "")
        dpg.set_value(f"arith_res_station_table_row{i}_col6", entry["param_Qk"] if entry["param_Qk"] is not None else "")
        dpg.set_value(f"arith_res_station_table_row{i}_col7", f"{entry['param_Vk']:.2f}" if entry["param_Vk"] is not None else "")
        dpg.set_value(f"arith_res_station_table_row{i}_col8", entry["execution_ends_at"] if entry["execution_ends_at"] is not None else "")
        dpg.set_value(f"arith_res_station_table_row{i}_col9", entry["instr_id"] if entry["instr_id"] is not None else "")

def handle_next_cycle(simulator):
    simulator.step()
    state = simulator.get_state()  # You implement this to return all relevant info
    update_ui(state)         # You implement this to update all tables/windows

def main():
    dpg.create_context()
    dpg.create_viewport(title="Tomasulo Visualizer", width=900, height=600)
    dpg.setup_dearpygui()


    simulator = build_simulator()

    dpg.add_window(tag="control_window", label="Control Panel", width=200, height=100)
    dpg.add_text(parent="control_window", default_value="Tomasulo Simulator Control")
    dpg.add_text(parent="control_window", default_value="Cycle: 0", tag="cycle_text")
    dpg.add_button(parent="control_window", label="Next Cycle", callback=lambda: handle_next_cycle(simulator))
    dpg.add_button(parent="control_window", label="Play", callback=lambda: print("Play pressed"))  # Implement play functionality as needed


    dpg.add_window(tag="instruction_window", label="Instruction Window")

    INSTRUCTION_COLUMNS = ["ID", "Instruction", "Issue", "EX Start", "EX End", "WB"]
    INIT_INSTRUCTION_ROWS = 6

    row_layout = lambda i: [str(i), "", "", "", "", "", ""]
    table = build_table("instruction_window", "instruction_table", INSTRUCTION_COLUMNS, INIT_INSTRUCTION_ROWS, row_layout)

    REGISTER_COLUMNS = ["Register", "Queue", "Value"]
    INIT_INT_REG_ROWS = NUM_INT_REGISTERS
    INIT_FLOAT_REG_ROWS = NUM_FLOAT_REGISTERS

    int_row_layout = lambda i: [f"R{i}", "", ""]
    float_row_layout = lambda i: [f"F{i}", "", ""]

    dpg.add_window(tag="int_register_window", label="Integer Register Window")
    int_table = build_table("int_register_window", "int_register_table", REGISTER_COLUMNS, INIT_INT_REG_ROWS, int_row_layout)

    dpg.add_window(tag="float_register_window", label="Float Register Window")
    float_table = build_table("float_register_window", "float_register_table", REGISTER_COLUMNS, INIT_FLOAT_REG_ROWS, float_row_layout)

    dpg.add_window(tag="load_res_station_window", label="Load Reservation Stations")
    LOAD_RES_STATION_COLUMNS = ["Name", "Busy", "Mid-EX", "Qi", "Vi", "Offset", "Address", "EX End", "Instr"]
    INIT_LOAD_RES_ROWS = 3
    load_row_layout = lambda i: [f"LD{i}", "", "", "", "", "", "", "", ""]
    load_table = build_table("load_res_station_window", "load_res_station_table", LOAD_RES_STATION_COLUMNS, INIT_LOAD_RES_ROWS, load_row_layout)

    dpg.add_window(tag="store_res_station_window", label="Store Reservation Stations")
    STORE_RES_STATION_COLUMNS = ["Name", "Busy", "Mid-EX", "Qi", "Vi", "Offset", "Qj", "Vj", "Address", "EX End", "Instr"]
    INIT_STORE_RES_ROWS = 3
    store_row_layout = lambda i: [f"ST{i}", "", "", "", "", "", "", "", "", "", ""]
    store_table = build_table("store_res_station_window", "store_res_station_table", STORE_RES_STATION_COLUMNS, INIT_STORE_RES_ROWS, store_row_layout)
    
    
    dpg.add_window(tag="arith_res_station_window", label="Arithmetic Reservation Stations")
    ARITH_RES_STATION_COLUMNS = ["Name", "OP", "Busy", "Mid-EX", "Qj", "Vj", "Qk", "Vk", "EX End", "Instr"]
    INIT_ARITH_RES_ROWS = 5
    arith_row_layout = lambda i: [f"TEMP{i}", "", "", "", "", "", "", "", "", ""]
    arith_table = build_table("arith_res_station_window", "arith_res_station_table", ARITH_RES_STATION_COLUMNS, INIT_ARITH_RES_ROWS, arith_row_layout)

    # Initial UI update
    state = simulator.get_state()
    update_ui(state)

    dpg.show_viewport()
    dpg.start_dearpygui()
    dpg.destroy_context()

if __name__ == "__main__":
    main()
