import json
import os

_USERS_PATH = None


def _get_path():
    global _USERS_PATH
    if _USERS_PATH is None:
        import config
        _USERS_PATH = os.path.join(config.WORKSPACE_ROOT, "data", "users.json")
        os.makedirs(os.path.dirname(_USERS_PATH), exist_ok=True)
    return _USERS_PATH


def _load():
    path = _get_path()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def _save(data):
    path = _get_path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_user(user_id, chat_id, username=None):
    data = _load()
    uid = str(user_id)
    if uid not in data:
        data[uid] = {}
    data[uid]["chat_id"] = chat_id
    if username:
        data[uid]["username"] = username
    _save(data)


def get_chat_id(user_id):
    data = _load()
    uid = str(user_id)
    entry = data.get(uid, {})
    return entry.get("chat_id")
