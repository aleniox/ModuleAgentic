import sys
from datetime import datetime


def _safe(text):
    if not isinstance(text, str):
        text = str(text)
    try:
        text.encode(sys.stdout.encoding or "utf-8")
        return text
    except UnicodeEncodeError:
        return text.encode(sys.stdout.encoding or "utf-8", errors="replace").decode(sys.stdout.encoding or "utf-8")


def info(tag, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][{tag}] {_safe(msg)}", flush=True)


def step(user_id, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][USER:{user_id}] {_safe(msg)}", flush=True)


def tool(name, params, status):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][TOOL] {_safe(name)} {_safe(str(params)[:80])} -> {status}", flush=True)


def approval(user_id, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][APPROVE] User {user_id}: {_safe(msg)}", flush=True)


def error(tag, msg):
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"[{ts}][ERROR][{tag}] {_safe(msg)}", flush=True)
