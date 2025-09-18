import dearpygui.dearpygui as dpg
from typing import List, Callable

class TableRow:
    def __init__(self, row_id: str, values: List[str]):
        self.row_id = row_id
        self.values = values

    def update(self, new_values: List[str]):
        self.values = new_values
        for col_index, value in enumerate(new_values):
            dpg.set_value(f"{self.row_id}_col{col_index}", value)

class Table:
    def __init__(self, parent:str,  table_id: str, columns: List[str]):
        self.table_id: str = table_id
        self.columns: List[str] = columns
        self.rows: List[TableRow] = []

        with dpg.table(parent=parent, header_row=True, tag=self.table_id, policy=dpg.mvTable_SizingStretchProp, resizable=True):
            for col in columns:
                dpg.add_table_column(label=col)

    def fill_with_empty_rows(self, num_rows: int):
        for i in range(num_rows):
            self.add_row(["" for _ in self.columns])

    def add_row(self, values: List[str]):
        row_id = f"{self.table_id}_row{len(self.rows)}"
        new_row = TableRow(row_id, values)
        self.rows.append(new_row)

        with dpg.table_row(parent=self.table_id, tag=row_id):
            for col_index, value in enumerate(values):
                dpg.add_text(value, tag=f"{row_id}_col{col_index}")

    def update_row(self, row_index: int, new_values: List[str]):
        if 0 <= row_index < len(self.rows):
            self.rows[row_index].update(new_values)

    def delete_row(self, row_index: int):
        if 0 <= row_index < len(self.rows):
            row = self.rows.pop(row_index)
            dpg.delete_item(row.row_id)
    
    def clear(self):
        for row in self.rows:
            dpg.delete_item(row.row_id)
        self.rows.clear()


def build_table(parent:str, table_id: str, columns: List[str], num_rows: int, row_layout: Callable[[int], List[str]]) -> Table:
    table = Table(parent, table_id, columns)
    for i in range(num_rows):
        table.add_row(row_layout(i))
    return table

if __name__ == "__main__":
    dpg.create_context()
    dpg.create_viewport(title="Table Example", width=600, height=400)
    dpg.setup_dearpygui()



    def row_amount_callback(sender, app_data):
        table.clear()
        table.fill_with_empty_rows(app_data)

    with dpg.window(tag="xd", label="Table Window"):
        table = Table("xd", "example_table", ["ID", "Name", "Value"])
        table.add_row(["1", "Item A", "100"])
        table.add_row(["2", "Item B", "200"])
        table.add_row(["3", "Item C", "300"])

    with dpg.window(label="Controls", pos=(620, 10), width=250, height=150):
        dpg.add_input_int(label="Number of Rows", default_value=3, min_value=0, callback=row_amount_callback)

    dpg.show_viewport()
    dpg.start_dearpygui()
    dpg.destroy_context()
