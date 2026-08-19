import os
import re
import json
import sys
import requests

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_DIR = os.path.dirname(_SCRIPT_DIR)
sys.path.insert(0, _PROJECT_DIR)
sys.path.insert(0, _SCRIPT_DIR)
from agent_configs import AGENT_CONFIGS
from tools import DocEngine

LLM_API = os.getenv("LLM_API_URL", "http://10.0.99.116:8070/v1/chat/completions")
MAX_STEPS = 30
MAX_RETRIES = 3


def call_api_llm(messages: list[dict], model: str = "gpt-4o-mini", stream: bool = False) -> tuple[str | None, dict]:
    payload = {
        "model": model,
        "messages": messages,
        "stream": stream,
        "options": {"temperature": 0.0, "top_p": 0.95, "top_k": 64, "num_ctx": 40000},
        "chat_template_kwargs": {"enable_thinking": False},
    }
    resp = requests.post(LLM_API, json=payload, stream=stream, timeout=120)
    if resp.status_code != 200:
        return None, {}
    data = resp.json()
    print(data.get("usage", data))
    return data["choices"][0]["message"]["content"], data.get("usage", {})


# ── Render system prompt ──────────────────────────────────────────

def render_tool_description(tool: dict) -> str:
    lines = [f'<tool name="{tool["name"]}">']
    lines.append(f"  Mô tả: {tool['description']}")
    if tool.get("input"):
        lines.append("  Input:")
        for name, typ, required, desc in tool["input"]:
            req = "required" if required else "optional"
            lines.append(f"    - {name} ({typ}, {req}): {desc}")
    lines.append(f"  Output: {tool['output']}")
    lines.append("</tool>")
    return "\n".join(lines)


def render_tool_descriptions(config: dict) -> str:
    return "\n".join(render_tool_description(t) for t in config.get("tools", []))


def render_rules(rules: list[str]) -> str:
    return "\n".join(f"- R{i+1}: {rule}" for i, rule in enumerate(rules))


def render_personality(personality: list[str]) -> str:
    return "\n".join(f"- {item}" for item in (personality or []))


def load_template(template_path: str) -> str:
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template file not found: {template_path}")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read()


def render_system_prompt(template_path: str, agent_id: str = "AgentTool") -> str:
    config = AGENT_CONFIGS.get(agent_id)
    if not config:
        raise ValueError(f"Unknown agent_id: {agent_id}")

    template = load_template(template_path)
    template = template.replace("{identity}", config.get("identity", ""))
    template = template.replace("{reasoning_framework}", config.get("reasoning_framework", ""))
    template = template.replace("{tool_descriptions}", render_tool_descriptions(config))
    template = template.replace("{rules}", render_rules(config.get("rules", [])))
    template = template.replace("{personality}", render_personality(config.get("personality", [])))
    return template


# ── Parse LLM output ──────────────────────────────────────────────

def parse_actions(text: str):
    m_json = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    json_block = m_json.group(1) if m_json else text

    try:
        cleaned = " ".join(line.strip() for line in json_block.split("\n"))
        return json.loads(cleaned.strip())
    except json.JSONDecodeError:
        pass

    if "final_answer" in text:
        answer_text = ""
        if m_json:
            answer_text = text[m_json.end():].strip()
        else:
            m_ans = re.search(r'"answer"\s*:\s*"([^"]*)"', text)
            if m_ans:
                answer_text = m_ans.group(1)
        if answer_text:
            return [{"reason": "Hoàn thành tác vụ",
                     "next_action": "final_answer",
                     "input": {"answer": answer_text},
                     "context": ""}]

    m_action = re.search(r'"next_action"\s*:\s*"([^"]+)"', text)
    if m_action:
        action_name = m_action.group(1)
        inp = {}
        for kv in re.finditer(r'"(\w+)"\s*:\s*("[^"]*"|[\d.]+)', text):
            key, val = kv.group(1), kv.group(2)
            if key in ("next_action", "reason", "context"):
                continue
            try:
                val = json.loads(val)
            except (json.JSONDecodeError, ValueError):
                val = val.strip('"')
            inp[key] = val
        if action_name == "final_answer":
            inp["answer"] = inp.get("answer", "Kết quả bị thiếu do lỗi parse.")
        return [{"reason": "Parsed from incomplete JSON",
                 "next_action": action_name, "input": inp, "context": ""}]

    raise json.JSONDecodeError("Không thể parse JSON từ LLM output", text, 0)


# ── Build user message ────────────────────────────────────────────

def build_user_message(query: str, step: int, state: dict, action_history: str) -> str:
    state_lines = [
        "<current_state>",
        f"  loaded_files: {state.get('loaded_files', [])}",
        f"  current_file: \"{state.get('current_file')}\"",
        f"  analysis_done: {state.get('analysis_done', [])}",
        "</current_state>",
    ]
    return f"""<query>{query}</query>
<step>{step}/{MAX_STEPS}</step>

{chr(10).join(state_lines)}

<history>
{action_history if action_history else "Chưa có action nào."}
</history>

<task>
Dựa vào <current_state> và <history>, hãy chọn bước tiếp theo.

Quy trình phân tích nội bộ cần xem xét đầy đủ các khía cạnh 5W1H trước khi chọn next_action:

  Bước 1 - WHO (Ai?):   Ai có liên quan? Ai thực hiện? Ai bị tác động?
  Bước 2 - WHAT (Cái gì?): Bản chất vấn đề? Dữ kiện gì? Mục tiêu gì?
  Bước 3 - WHERE (Ở đâu?): File nào? Trang nào? Bối cảnh nào?
  Bước 4 - WHEN (Khi nào?): Mốc thời gian? Trình tự? Deadline?
  Bước 5 - WHY (Tại sao?): Nguyên nhân gốc rễ? Động cơ? Mục đích?
  Bước 6 - HOW (Như thế nào?): → Đúc kết từ 5 bước trên để chọn tool + tham số.

Định dạng chỉ một JSON duy nhất:
{{
  "reason": "<Tóm tắt ngắn gọn lý do lựa chọn hành động, không mô tả toàn bộ quá trình suy luận>",
  "next_action": "...",
  "input": {...}
}}

Chỉ gọi MỘT tool duy nhất mỗi lượt.
</task>"""


# ── Dispatch tool ─────────────────────────────────────────────────

def dispatch_tool(engine: DocEngine, action: str, inp: dict) -> str:
    try:
        if action == "readDoc":
            return engine.readDoc(**inp)
        elif action == "analyzeDoc":
            return engine.analyzeDoc(**inp)
        elif action == "answerQuestion":
            return engine.answerQuestion(**inp)
        elif action == "askUser":
            return engine.askUser(**inp)
        elif action == "final_answer":
            return engine.final_answer(**inp)
        else:
            return f"Lỗi: Tool '{action}' không tồn tại."
    except Exception as e:
        return f"Lỗi thực thi tool '{action}': {e}"


# ── Agent loop ────────────────────────────────────────────────────

def agent_loop(query: str, template_path: str, agent_id: str = "AgentTool"):
    engine = DocEngine()
    history = ""
    action_counter = {}
    system_prompt = render_system_prompt(template_path, agent_id)

    for step in range(1, MAX_STEPS + 1):
        print(f"\n===== BƯỚC {step}/{MAX_STEPS} =====")

        state = engine.get_state()
        user_msg = build_user_message(query, step, state, history)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_msg},
        ]
        if history:
            messages.insert(1, {"role": "assistant", "content": history})

        content, usage = call_api_llm(messages)
        if not content:
            print("LLM không phản hồi")
            continue

        print(f"LLM: {content}")

        try:
            actions = parse_actions(content)
        except Exception as e:
            print(f"Parse JSON lỗi: {e}")
            continue
        print(actions)
        if isinstance(actions, dict):
            actions = [actions]

        for act in actions:
            action = act.get("next_action", "")
            inp = act.get("input", {})

            print(f"Tool: {action} | Input: {inp}")

            if action in ("final_answer", "error_missing_tool"):
                result = inp if isinstance(inp, str) else inp.get("answer", str(inp))
                print(f"\n{' KẾT THÚC ':=^60}")
                print(result)
                return result

            if action == "askUser":
                q = inp.get("question", "...")
                print(f"\n[❓ HỎI NGƯỜI DÙNG] {q}")
                feedback = input("→ Phản hồi của bạn: ").strip()
                result = f"User trả lời: {feedback}"
                print(f"[ĐÃ NHẬN] {feedback}")

            else:
                result = dispatch_tool(engine, action, inp)
                print(f"Kết quả: {result[:300]}")

            action_key = (action, frozenset(sorted(inp.items())))
            action_counter[action_key] = action_counter.get(action_key, 0) + 1
            if action_counter[action_key] >= MAX_RETRIES and "Lỗi" in result:
                print(f"\n⚠️ CẢNH BÁO: '{action}' lỗi {MAX_RETRIES} lần liên tiếp. Dừng lại.")
                result = f"HẾT HẠN: Tool '{action}' lỗi {MAX_RETRIES} lần."

            history += f"\nBước {step}: {action}({inp}) → {result[:200]}"

            if "HẾT HẠN" in result:
                return "Không thể hoàn thành do lỗi lặp lại."

    print("\nHẾT BƯỚC. Không hoàn thành trong thời gian cho phép.")
    return "Không thể hoàn thành trong thời gian cho phép."


# ── Entry point ───────────────────────────────────────────────────

def agent_main(user_prompt: str, agent_id: str = "AgentTool"):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    template_path = os.path.join(script_dir, "system_prompt.xml")
    return agent_loop(user_prompt, template_path, agent_id)


if __name__ == "__main__":
    import sys as _sys
    query = " ".join(_sys.argv[1:]) if len(_sys.argv) > 1 else "Giúp tôi tìm tài liệu excel"
    result = agent_main(query)
    print(f"\n{' KẾT QUẢ ':=^60}")
    print(result)
