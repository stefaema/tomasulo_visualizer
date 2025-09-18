from backend.config import FUNCTIONAL_UNITS
class ReservationStationEntry:
    def __init__(self, name):
        self.name = name
        self.busy = False
        self.is_executing = False
        self.instr_id = -1
        self.op = None
    
    def is_executable(self):
        raise NotImplementedError("Must be implemented in subclasses")
    def reset(self):
        self.busy = False
        self.is_executing = False
        self.instr_id = -1
        self.op = None

class ALUStationEntry(ReservationStationEntry):
    def __init__(self, name):
        super().__init__(name)
        self.param_Qj = None
        self.param_Vj = None
        self.param_Qk = None
        self.param_Vk = None
        self.execution_ends_at = None

    def is_executable(self, res_stations=None):
        return self.param_Qj is None and self.param_Qk is None
    
    def reset(self):
        super().reset()
        self.param_Qj = None
        self.param_Vj = None
        self.param_Qk = None
        self.param_Vk = None
        self.execution_ends_at = None

    def to_dict(self):
        return {
            "name": self.name,
            "busy": self.busy,
            "is_executing": self.is_executing,
            "instr_id": self.instr_id,
            "op": self.op,
            "param_Qj": self.param_Qj,
            "param_Vj": self.param_Vj,
            "param_Qk": self.param_Qk,
            "param_Vk": self.param_Vk,
            "execution_ends_at": self.execution_ends_at
        }

class LoadBufferEntry(ReservationStationEntry):
    def __init__(self, name):
        super().__init__(name)
        self.base_Qi = None
        self.base_Vi = None
        self.offset = None
        self.effective_address = None
        self.execution_ends_at = None

    def is_executable(self, res_stations):
        # First: check if base register is ready
        if self.base_Qi is not None:
            return False
        # If base is ready, compute effective address
        if self.effective_address is None:
            self.effective_address = self.base_Vi + self.offset
        # Then: check for prior store instructions
        for station_entry in res_stations.stations.get("Store", []):
            # We have a problem if there's a prior store that is still busy and doesn't have its address computed yet
            if station_entry.busy and station_entry.instr_id < self.instr_id:
                if station_entry.base_Qi is not None:
                    print(f"Load {self.name} waiting for prior store {station_entry.name}. Address unknown.")
                    return False
                if station_entry.effective_address is None:
                    station_entry.effective_address = station_entry.base_Vi + int(station_entry.offset)
                if station_entry.effective_address == self.effective_address:
                    print(f"Load {self.name} waiting for prior store {station_entry.name}. Address conflict.")
                    return False
        return True
    
    def reset(self):
        super().reset()
        self.base_Qi = None
        self.base_Vi = None
        self.offset = None
        self.effective_address = None
        self.execution_ends_at = None

    def to_dict(self):
        return {
            "name": self.name,
            "busy": self.busy,
            "is_executing": self.is_executing,
            "instr_id": self.instr_id,
            "op": self.op,
            "base_Qi": self.base_Qi,
            "base_Vi": self.base_Vi,
            "offset": self.offset,
            "effective_address": self.effective_address,
            "execution_ends_at": self.execution_ends_at
        }

class StoreBufferEntry(ReservationStationEntry):
    def __init__(self, name):
        super().__init__(name)
        self.base_Qi = None
        self.base_Vi = None
        self.offset = None
        self.data_Qj = None
        self.data_Vj = None
        self.effective_address = None
        self.execution_ends_at = None
    
    def is_executable(self, res_stations):
        # Frist: Are base and data ready?
        if self.base_Qi is not None or self.data_Qj is not None:
            return False
        # If base is ready, compute effective address
        if self.effective_address is None:
            self.effective_address = self.base_Vi + self.offset
        
        # Then: check for prior store OR load instructions
        for station_entry in res_stations.stations.get("Store", []) + res_stations.stations.get("Load", []):
            # We have a problem if there's a prior store or load that is still busy and doesn't have its address computed yet
            if station_entry.busy and station_entry.instr_id < self.instr_id:
                if station_entry.base_Qi is not None:
                    print(f"Store {self.name} waiting for prior instruction {station_entry.name}. Address unknown.")
                    return False
                if station_entry.effective_address is None:
                    station_entry.effective_address = station_entry.base_Vi + int(station_entry.offset)
                if station_entry.effective_address == self.effective_address:
                    print(f"Store {self.name} waiting for prior instruction {station_entry.name}. Address conflict.")
                    return False
        return True

    def reset(self):
        super().reset()
        self.base_Qi = None
        self.base_Vi = None
        self.offset = None
        self.data_Qj = None
        self.data_Vj = None
        self.effective_address = None
        self.execution_ends_at = None
    
    def to_dict(self):
        return {
            "name": self.name,
            "busy": self.busy,
            "is_executing": self.is_executing,
            "instr_id": self.instr_id,
            "op": self.op,
            "base_Qi": self.base_Qi,
            "base_Vi": self.base_Vi,
            "offset": self.offset,
            "data_Qj": self.data_Qj,
            "data_Vj": self.data_Vj,
            "effective_address": self.effective_address,
            "execution_ends_at": self.execution_ends_at
        }

# Map operation names to entry classes
def get_entry_class(fu):
    op_names = [op.name for op in fu.operations]
    if any(op in ("FADD", "FSUB", "FMUL", "FDIV") for op in op_names):
        return ALUStationEntry
    elif any(op == "FL" for op in op_names):
        return LoadBufferEntry
    elif any(op == "FS" for op in op_names):
        return StoreBufferEntry
    else:
        raise ValueError(f"Unknown functional unit operations: {op_names}")

class ReservationStations:
    def __init__(self):
        self.stations = {}
        self.executing_counts = {fu.name: 0 for fu in FUNCTIONAL_UNITS}
        self.issue_counts = {fu.name: fu.issue for fu in FUNCTIONAL_UNITS}
        for fu in FUNCTIONAL_UNITS:
            entry_class = get_entry_class(fu)
            self.stations[fu.name] = [entry_class(f"{fu.name}{i}") for i in range(fu.slots)]

    def get_free_station_entry(self, unit_name):
        for station in self.stations.get(unit_name, []):
            if not station.busy:
                return station
        return None

    def __getattr__(self, name:str):
        # Allows calls like get_free_add_station, get_free_mul_station, etc.
        if name.startswith("get_free_") and name.endswith("_station"):
            unit = name[len("get_free_"):-len("_station")]
            unit = unit.capitalize()
            return lambda: self.get_free_station_entry(unit)
        elif name.startswith("get_free_") and name.endswith("_buffer"):
            unit = name[len("get_free_"):-len("_buffer")]
            unit = unit.capitalize()
            return lambda: self.get_free_station_entry(unit)
        raise AttributeError(f"'ReservationStations' object has no attribute '{name}'")

    def to_dict(self):
        return {unit: [entry.to_dict() for entry in entries] for unit, entries in self.stations.items()}
