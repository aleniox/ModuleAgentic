import json
import os
from datetime import time, datetime
from openpyxl import load_workbook
import config


def _cell_str(val):
    if val is None:
        return ""
    if isinstance(val, time):
        return val.strftime("%H:%M")
    if isinstance(val, datetime):
        return val.strftime("%H:%M") if val.hour or val.minute else ""
    return str(val).strip()


def read_schedule():
    path = config.SCHEDULE_FILE
    if not os.path.exists(path):
        _create_default_schedule(path)
        return []

    wb = load_workbook(path)
    schedules = []

    if "Lich" in wb.sheetnames:
        ws = wb["Lich"]
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        for row in rows:
            if not row or not row[0]:
                continue
            name = _cell_str(row[0]) if len(row) > 0 else ""
            trigger_type = _cell_str(row[1]) if len(row) > 1 else "daily"
            trigger_value = _cell_str(row[2]) if len(row) > 2 else "08:00"
            days = _cell_str(row[3]) if len(row) > 3 else "*"
            task_type = _cell_str(row[4]) if len(row) > 4 else "send_message"
            task_config_raw = _cell_str(row[5]) if len(row) > 5 else "{}"
            active = _cell_str(row[6]).lower() if len(row) > 6 else "yes"

            if active == "yes":
                try:
                    task_config = json.loads(task_config_raw) if task_config_raw.startswith("{") else {"text": task_config_raw}
                except json.JSONDecodeError:
                    task_config = {"text": task_config_raw}

                chat_id_raw = _cell_str(row[7]) if len(row) > 7 else ""
                chat_id_val = int(chat_id_raw) if chat_id_raw else config.DEFAULT_CHAT_ID

                schedules.append({
                    "name": name,
                    "trigger_type": trigger_type,
                    "trigger_value": trigger_value,
                    "days": days,
                    "task_type": task_type,
                    "task_config": task_config,
                    "active": True,
                    "chat_id": chat_id_val,
                })

    if "TKB" in wb.sheetnames:
        ws = wb["TKB"]
        rows = list(ws.iter_rows(values_only=True))
        if len(rows) > 1:
            day_names = ["thu_2", "thu_3", "thu_4", "thu_5", "thu_6", "thu_7", "chu_nhat"]
            day_nums = [2, 3, 4, 5, 6, 7, 8]
            header = rows[0]
            col_offset = None
            for i, h in enumerate(header):
                if h:
                    h_str = str(h).lower().strip()
                    if h_str.startswith("thu") or h_str.startswith("ch"):
                        col_offset = i
                        break
            if col_offset is None:
                col_offset = 2

            for row in rows[1:]:
                if not row:
                    continue
                time_col = 1 if len(row) > 1 else 0
                time_val = _cell_str(row[time_col]) if len(row) > time_col else ""
                for i in range(col_offset, min(len(row), col_offset + 7)):
                    cell_val = _cell_str(row[i])
                    if cell_val and cell_val != "-":
                        task_name = str(cell_val).strip()
                        day_idx = i - col_offset
                        if day_idx < len(day_nums):
                            schedules.append({
                                "name": f"{task_name}_{day_names[day_idx]}_{time_val.replace(':', '')}",
                                "trigger_type": "weekly",
                                "trigger_value": time_val,
                                "days": str(day_nums[day_idx]),
                                "task_type": "send_message",
                                "task_config": {"text": f"[Lich TKB] {task_name}"},
                                "active": True,
                                "tkb_task_name": task_name,
                            })

    wb.close()
    return schedules


def _create_default_schedule(path):
    from openpyxl import Workbook
    from openpyxl.styles import numbers
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb = Workbook()

    ws1 = wb.active
    ws1.title = "Lich"
    ws1.append(["Ten", "Loai TG", "TG / Cron", "Ngay", "Loai Task", "Cau hinh", "Kich hoat", "Chat ID"])
    ws1.append(["Vi du chao sang", "daily", "08:00", "2-7", "send_message", '{"text":"Chao buoi sang!"}', "yes", ""])
    ws1.column_dimensions["A"].width = 25
    ws1.column_dimensions["B"].width = 12
    ws1.column_dimensions["C"].width = 15
    ws1.column_dimensions["D"].width = 12
    ws1.column_dimensions["E"].width = 15
    ws1.column_dimensions["F"].width = 40
    ws1.column_dimensions["G"].width = 12

    # Set text format cho cac cot de tranh Excel auto-convert
    for row in ws1.iter_rows(min_row=2, max_row=2):
        for cell in row:
            cell.number_format = numbers.FORMAT_TEXT

    ws2 = wb.create_sheet("TKB")
    ws2.append(["", "Gio", "Thu 2", "Thu 3", "Thu 4", "Thu 5", "Thu 6", "Thu 7", "CN"])
    ws2.append(["1", "08:00", "Vi du chao sang", "", "", "", "", "", ""])
    ws2.column_dimensions["A"].width = 5
    for col in ["B", "C", "D", "E", "F", "G", "H", "I"]:
        ws2.column_dimensions[col].width = 20

    for row in ws2.iter_rows(min_row=2, max_row=2):
        for cell in row:
            cell.number_format = numbers.FORMAT_TEXT

    wb.save(path)
