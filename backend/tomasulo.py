from backend.registers import REGISTERS
from backend.instructions import Instruction, get_functional_unit_for_opcode, get_opcode_latency
from backend.res_stations import ReservationStations, ReservationStationEntry, ALUStationEntry, LoadBufferEntry, StoreBufferEntry
from backend.config import FUNCTIONAL_UNITS


class TomasuloSimulator:
    def __init__(self):
        self.registers = REGISTERS
        self.res_stations: ReservationStations = ReservationStations()
        self.instruction_queue: list[Instruction] = []
        self.cycle = 0
        self.completed_instructions: list[Instruction] = []

    def add_instruction(self, instr: Instruction):
        self.instruction_queue.append(instr)

    def get_first_not_issued_instruction(self) -> Instruction | None:
        for instr in self.instruction_queue:
            if getattr(instr, "issue_cycle", None) is None:
                return instr
        return None
    
    def get_state(self):
        return {
            "cycle": self.cycle,
            "registers": self.registers,
            "reservation_stations": self.res_stations.to_dict(),
            "instruction_queue": [instr.to_dict() for instr in self.instruction_queue],
            "completed_instructions": [instr.to_str(mode="raw") for instr in self.completed_instructions]
        }

    def issue(self):
        print(f"Cycle {self.cycle} - Issue Stage")
        # Take a non-issued instruction from the queue (if there is one) and try to issue it
        issued_instr:Instruction = self.get_first_not_issued_instruction()
        if not issued_instr:
            print(f"No available instruction to issue")
            return
        print(f"Issue attempt for: {issued_instr.to_str(mode='raw')}")
        station_entry: ReservationStationEntry = None

        # Find a free reservation station entry for this type of instruction
        functional_unit = get_functional_unit_for_opcode(issued_instr.opcode)
        print(f"{issued_instr.opcode} requires {functional_unit.name if functional_unit else 'None'} FU.")
        if not functional_unit:
            return

        station_entry = self.res_stations.get_free_station_entry(functional_unit.name)

        # If a free station entry is found, issue the instruction
        if station_entry:
            print(f"Issued {issued_instr}")
            issued_instr.issue_cycle = self.cycle
            station_entry.instr_id = issued_instr.id
            station_entry.busy = True
            station_entry.op = issued_instr.opcode
            
            if issued_instr.instr_type == "arithmetic":
                station_entry: ALUStationEntry = station_entry
                # ALU instructions have two operands (ignore immediate and logical instructions)

                op1_reg, op2_reg = issued_instr.operand_regs  # Retrieve names of operand registers
                result_reg = issued_instr.result_reg          # Retrieve name of result register

                station_entry.param_Qj = self.registers[op1_reg]["qi"]  # We use Qj and Qk to track which reservation station entry will produce the parameter, like a promise
                station_entry.param_Qk = self.registers[op2_reg]["qi"] 

                # If Qi is None, the value is ready and we can read it
                station_entry.param_Vj = self.registers[op1_reg]["value"] if station_entry.param_Qj is None else None
                station_entry.param_Vk = self.registers[op2_reg]["value"] if station_entry.param_Qk is None else None

                self.registers[result_reg]["qi"] = station_entry.name # By using Qi, we mark the register that will hold the result as "in use" by this station entry

                print(f"  Operand 1: {op1_reg} (Qi={station_entry.param_Qj}, Vj={station_entry.param_Vj})")
                print(f"  Operand 2: {op2_reg} (Qi={station_entry.param_Qk}, Vk={station_entry.param_Vk})")
                print(f"  Result: {result_reg} (Qi={self.registers[result_reg]['qi']})")

            elif issued_instr.instr_type == "load":
                station_entry: LoadBufferEntry = station_entry
                # Load instructions have one operand (base register) and an immediate offset
                base_reg = issued_instr.operand_regs[0]
                offset_value = issued_instr.immediate_value
                
                station_entry.base_Qi = self.registers[base_reg]["qi"] # We use Qi to track which reservation station entry will produce the base address, like a promise
                station_entry.base_Vi = self.registers[base_reg]["value"] if station_entry.base_Qi is None else None # If Qi is None, the value is ready and we can read it
                station_entry.offset = offset_value # Offset is always ready, it's an immediate

                self.registers[issued_instr.result_reg]["qi"] = station_entry.name # By using Qi, we mark the register that will hold the result as "in use" by this station entry

                print(f"  Base: {base_reg} (Qi={station_entry.base_Qi}, Vi={station_entry.base_Vi})")
                print(f"  Offset: {offset_value}")
                print(f"  Result: {issued_instr.result_reg} (Qi={self.registers[issued_instr.result_reg]['qi']})")

            elif issued_instr.instr_type == "store":
                station_entry: StoreBufferEntry = station_entry
                # Store instructions have one operand (base register) and an immediate offset
                base_reg = issued_instr.operand_regs[0]
                offset_value = issued_instr.immediate_value
                data_reg = issued_instr.result_reg

                station_entry.data_Qj = self.registers[data_reg]["qi"] # We use Qj to track which register will produce the data to store, like a promise
                station_entry.data_Vj = self.registers[data_reg]["value"] if station_entry.data_Qj is None else None

                station_entry.base_Qi = self.registers[base_reg]["qi"]
                station_entry.base_Vi = self.registers[base_reg]["value"] if station_entry.base_Qi is None else None

                station_entry.offset = offset_value
            else:
                raise ValueError(f"Unknown instruction type: {issued_instr.instr_type}")
        else:
            print(f"[Structural Stall] No free entry for {issued_instr.opcode} in {functional_unit.name}")
        print("")

    def execute(self):
        print(f"Cycle {self.cycle} - Execute Stage")
        for fu_name, station_list in self.res_stations.stations.items():
            for entry in station_list:
                # Check for an instruction that is waiting and is now ready to begin
                fu = next((fu for fu in FUNCTIONAL_UNITS if fu.name == fu_name), None)
                fu_can_execute = self.res_stations.executing_counts[fu_name] <= self.res_stations.issue_counts[fu_name] if fu.pipelined else self.res_stations.executing_counts[fu_name] < self.res_stations.issue_counts[fu_name]
                if entry.busy and not entry.is_executing and entry.is_executable(self.res_stations) and fu_can_execute: # Changed to <= to allow pipelining at the FU (breaks if OP is not pipelined)
                    entry.is_executing = True
                    latency = get_opcode_latency(entry.op)
                    entry.execution_ends_at = self.cycle + latency - 1  # Finishes AT THE END of the target cycle
                    self.res_stations.executing_counts[fu_name] += 1
                    instr = self.instruction_queue[entry.instr_id]
                    instr.exec_start_cycle = self.cycle
                    print(f"  Started executing {entry.name} ({entry.op}). Will finish at end of cycle {entry.execution_ends_at}.")
            
    def write_back(self):
        print(f"Cycle {self.cycle} - Write Back Stage")
        results_to_broadcast = []
        
        # Step 1: Find all stations that finished in the PREVIOUS cycle
        for fu_name, station_list in self.res_stations.stations.items():
            for entry in station_list:
                # An instruction is ready for write-back if the current cycle is AFTER its completion cycle
                if entry.busy and entry.is_executing and entry.execution_ends_at is not None and self.cycle > entry.execution_ends_at:
                    entry.is_executing = False
                    self.res_stations.executing_counts[fu_name] -= 1
                    instr = self.instruction_queue[entry.instr_id]
                    instr.exec_end_cycle = self.cycle - 1
                    instr.write_back_cycle = self.cycle
                    
                    if isinstance(entry, StoreBufferEntry):
                        print(f"  {entry.name} (Store) commits to memory.")
                        # # In a real sim, you'd update a memory object here
                        # self.completed_instructions.append(instr)
                        # entry.reset() # Store is done, just reset it
                    else:
                        result = 100.0 # Placeholder for a real calculation
                        print(f"  {entry.name} ({instr.opcode}) finished. Result={result}. Broadcasting on CDB.")
                        results_to_broadcast.append({
                            "source_name": entry.name, "value": result, "entry_to_reset": entry, "instr": instr
                        })

        # Step 2: Broadcast all results on the CDB
        for result in results_to_broadcast:
            source = result["source_name"]
            value = result["value"]
            
            # Update register file
            for reg in self.registers.values():
                if reg["qi"] == source:
                    reg["value"] = value
                    reg["qi"] = None
            
            # Update waiting reservation stations
            for station_list in self.res_stations.stations.values():
                for entry in station_list:
                    if entry.busy:
                        if hasattr(entry, 'param_Qj') and entry.param_Qj == source: entry.param_Vj, entry.param_Qj = value, None
                        if hasattr(entry, 'param_Qk') and entry.param_Qk == source: entry.param_Vk, entry.param_Qk = value, None
                        if hasattr(entry, 'base_Qi') and entry.base_Qi == source: entry.base_Vi, entry.base_Qi = value, None
                        if hasattr(entry, 'data_Qj') and entry.data_Qj == source: entry.data_Vj, entry.data_Qj = value, None
            
            # Step 3: Free the station
            result["entry_to_reset"].reset()
            self.completed_instructions.append(result["instr"])

    def step(self):
        self.cycle += 1

        self.execute()
        self.write_back()
        self.issue()
