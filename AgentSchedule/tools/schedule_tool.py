import json
from tools.registry import registry, Tool
from scheduler.excel_reader import read_schedule
from scheduler.excel_writer import add_schedule_entry, remove_schedule_entry
from user_store import get_chat_id

_current_user_id = None


def set_current_user_id(uid):
    global _current_user_id
    _current_user_id = uid


async def read_schedule_tool():
    try:
        schedules = read_schedule()
        if not schedules:
            return "Khong co lich trinh nao."
        lines = ["LICH TRINH HIEN TAI:"]
        for i, s in enumerate(schedules, 1):
            active = "BAT" if s.get("active", False) else "TAT"
            days = s.get("days", "*") or "*"
            lines.append(
                f"{i}. {s['name']} | {s['trigger_type']} {s['trigger_value']} "
                f"| ngay: {days} | task: {s['task_type']} | {active}"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"Loi doc lich: {e}"


async def add_schedule_tool(
    name: str, trigger_type: str, trigger_value: str,
    task_type: str, task_config: str, days: str = "*"
):
    try:
        config_dict = json.loads(task_config) if isinstance(task_config, str) else {"text": task_config}
        chat_id = get_chat_id(_current_user_id)
        add_schedule_entry(name, trigger_type, trigger_value, days, task_type, config_dict, chat_id=chat_id)
        return f"Da them lich '{name}' thanh cong."
    except Exception as e:
        return f"Loi them lich: {e}"


async def remove_schedule_tool(name: str):
    try:
        result = remove_schedule_entry(name)
        return result
    except Exception as e:
        return f"Loi xoa lich: {e}"


async def get_current_time():
    from datetime import datetime
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")


registry.register(Tool(
    name="read_schedule",
    description="Xem lich trinh hien tai tu Excel",
    parameters={},
    fn=read_schedule_tool,
))
registry.register(Tool(
    name="add_schedule",
    description="Them lich trinh moi vao Excel",
    parameters={
        "name": "Ten lich",
        "trigger_type": "Loai: daily/weekly/interval/cron",
        "trigger_value": "Gia tri: HH:MM / so phut / cron expression",
        "task_type": "Loai task: send_message/run_script",
        "task_config": "JSON config hoac text cua task",
        "days": "Ngay trong tuan (2-7, * = hang ngay)",
    },
    fn=add_schedule_tool,
    requires_approval=True,
))
registry.register(Tool(
    name="remove_schedule",
    description="Xoa lich trinh khoi Excel",
    parameters={"name": "Ten lich can xoa"},
    fn=remove_schedule_tool,
    requires_approval=True,
))
registry.register(Tool(
    name="get_current_time",
    description="Lay thoi gian hien tai",
    parameters={},
    fn=get_current_time,
))
