import os
import config
from tools.registry import registry, Tool


def _resolve_path(path):
    if not os.path.isabs(path):
        path = os.path.join(config.WORKSPACE_ROOT, path)
    return os.path.normpath(path)


async def read_file(path: str):
    full = _resolve_path(path)
    if not os.path.exists(full):
        return f"File khong ton tai: {path}"
    if not full.startswith(config.WORKSPACE_ROOT):
        return "Khong duoc phep doc file ben ngoai workspace."
    try:
        with open(full, "r", encoding="utf-8") as f:
            content = f.read()
        if len(content) > config.MAX_TOOL_OUTPUT_LENGTH:
            content = content[:config.MAX_TOOL_OUTPUT_LENGTH] + "\n...(tron)>>"
        return content
    except Exception as e:
        return f"Loi doc file: {e}"


async def write_file(path: str, content: str):
    full = _resolve_path(path)
    if not full.startswith(config.WORKSPACE_ROOT):
        return "Khong duoc phep ghi file ben ngoai workspace."
    try:
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Da ghi file: {path}"
    except Exception as e:
        return f"Loi ghi file: {e}"


async def list_dir(path: str = "."):
    full = _resolve_path(path)
    if not os.path.exists(full):
        return f"Thu muc khong ton tai: {path}"
    if not full.startswith(config.WORKSPACE_ROOT):
        return "Khong duoc phep xem ben ngoai workspace."
    try:
        items = os.listdir(full)
        if not items:
            return "(thu muc rong)"
        lines = []
        for item in sorted(items):
            item_path = os.path.join(full, item)
            prefix = "📁 " if os.path.isdir(item_path) else "📄 "
            lines.append(f"{prefix}{item}")
        return "\n".join(lines)
    except Exception as e:
        return f"Loi doc thu muc: {e}"


async def delete_file(path: str):
    full = _resolve_path(path)
    if not os.path.exists(full):
        return f"File khong ton tai: {path}"
    if not full.startswith(config.WORKSPACE_ROOT):
        return "Khong duoc phep xoa file ben ngoai workspace."
    try:
        os.remove(full)
        return f"Da xoa file: {path}"
    except Exception as e:
        return f"Loi xoa file: {e}"


registry.register(Tool(
    name="read_file",
    description="Doc noi dung file",
    parameters={"path": "Duong dan file"},
    fn=read_file,
))
registry.register(Tool(
    name="write_file",
    description="Ghi noi dung vao file",
    parameters={"path": "Duong dan file", "content": "Noi dung can ghi"},
    fn=write_file,
    requires_approval=True,
))
registry.register(Tool(
    name="list_dir",
    description="Xem danh sach file trong thu muc",
    parameters={"path": "Duong dan thu muc (mac dinh: .)"},
    fn=list_dir,
))
registry.register(Tool(
    name="delete_file",
    description="Xoa file",
    parameters={"path": "Duong dan file can xoa"},
    fn=delete_file,
    requires_approval=True,
))
