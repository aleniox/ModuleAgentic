import json
import os
from openpyxl import load_workbook
import config


def add_schedule_entry(name, trigger_type, trigger_value, days, task_type, task_config, chat_id=None):
    path = config.SCHEDULE_FILE
    if not os.path.exists(path):
        from scheduler.excel_reader import _create_default_schedule
        _create_default_schedule(path)

    wb = load_workbook(path)
    if "Lich" not in wb.sheetnames:
        ws = wb.create_sheet("Lich")
        ws.append(["Ten", "Loai TG", "TG / Cron", "Ngay", "Loai Task", "Cau hinh", "Kich hoat", "Chat ID"])
    else:
        ws = wb["Lich"]

    config_str = json.dumps(task_config, ensure_ascii=False) if isinstance(task_config, dict) else str(task_config)
    ws.append([name, trigger_type, trigger_value, days, task_type, config_str, "yes", str(chat_id) if chat_id else ""])
    wb.save(path)
    return f"Da them lich '{name}'"


def remove_schedule_entry(name):
    path = config.SCHEDULE_FILE
    if not os.path.exists(path):
        return f"File Excel khong ton tai"

    wb = load_workbook(path)
    if "Lich" not in wb.sheetnames:
        return f"Sheet 'Lich' khong ton tai"

    ws = wb["Lich"]
    found = False
    for row_idx in range(2, ws.max_row + 1):
        cell_val = ws.cell(row=row_idx, column=1).value
        if cell_val and str(cell_val).strip() == name:
            ws.delete_rows(row_idx)
            found = True
            break

    if found:
        wb.save(path)
        return f"Da xoa lich '{name}'"
    return f"Khong tim thay lich '{name}'"
