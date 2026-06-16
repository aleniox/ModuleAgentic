"""Agent Tử Vi - LLM-powered Astrology Interpretation Agent

Sử dụng LLM để điều phối:
- Phân tích rule-based (astrology_tool)
- Tra cứu internet (web_search)
- Tra cứu sách vở (knowledge_base)
- Tổng hợp luận giải chi tiết
"""
import os
import json
import re
import inspect
import logging
from datetime import datetime
from typing import Optional

from dotenv import load_dotenv
import requests

from engine.astrology_engine import AstrologyEngine

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("tuvi")

LLM_API = os.getenv("LLM_API_URL", "http://10.0.99.116:8070/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "")
MAX_STEPS = int(os.getenv("MAX_STEPS", "50"))
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))

SKIP_METHODS = {'__init__', 'create_chart', '_charts'}


class TuViAgent:
    """LLM Agent for Tử Vi interpretation."""

    def __init__(self):
        self.engine = AstrologyEngine()
        self._chart_id: Optional[str] = None
        self._chart_data: Optional[dict] = None

    # ─── Chart Management ───

    def load_chart(self, day: int, month: int, year: int, hour: int,
                   gender: str, name: str = "") -> str:
        """Tạo lá số và lưu vào agent."""
        self._chart_id = self.engine.create_chart(
            day=day, month=month, year=year,
            hour=hour, gender=gender, name=name
        )
        # Pre-parse chart_data for analysis tools
        chart_json = self.engine.get_chart_json(self._chart_id)
        self._chart_data = json.loads(chart_json)
        overview = self.engine.get_chart_overview(self._chart_id)
        return f"✅ Đã tạo lá số cho {name or '(chưa có tên)'}\n{overview}"

    def get_chart_summary(self) -> str:
        """Lấy thông tin tóm tắt lá số."""
        if not self._chart_id:
            return "Chưa có lá số."
        return self.engine.get_chart_overview(self._chart_id)

    # ─── Tool Building ───

    def build_tool_descriptions(self) -> str:
        """Tự động sinh danh sách tool từ các method public của engine."""
        lines = []
        for name in sorted(dir(self.engine)):
            if name.startswith('_') or name in SKIP_METHODS:
                continue
            method = getattr(self.engine, name, None)
            if not callable(method):
                continue
            doc = inspect.getdoc(method) or "Không có mô tả."
            sig = inspect.signature(method)
            params = list(sig.parameters.keys())
            param_str = ', '.join(p for p in params if p != 'self')
            # Skip methods that need chart_id as internal
            if param_str.startswith('chart_id'):
                param_str = param_str.replace('chart_id', '(chart_id tự động)', 1)
            if not param_str:
                param_str = "Không có tham số"
            lines.append(f"- `{name}({param_str})`: {doc}")
        return '\n'.join(lines)

    # ─── LLM Communication ───

    def call_llm(self, system: str, user: str) -> tuple[Optional[str], dict]:
        """Gọi LLM API."""
        payload = {
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "stream": False,
            "options": {
                "temperature": TEMPERATURE,
                "top_p": 0.95,
                "top_k": 64,
                "num_ctx": 40000,
            },
            "chat_template_kwargs": {"enable_thinking": False},
        }
        try:
            resp = requests.post(LLM_API, json=payload, stream=False, timeout=120)
            if resp.status_code != 200:
                log.error(f"LLM API error: {resp.status_code} - {resp.text[:200]}")
                return None, {}
            data = resp.json()
            usage = data.get("usage", {})
            if usage:
                log.info(f"Token usage: {usage}")
            content = data["choices"][0]["message"]["content"]
            return content, usage
        except requests.exceptions.Timeout:
            log.error("LLM API timeout")
            return None, {"error": "timeout"}
        except Exception as e:
            log.error(f"LLM API error: {e}")
            return None, {"error": str(e)}

    def parse_actions(self, text: str) -> list[dict]:
        """Parse JSON action từ phản hồi LLM."""
        # Tìm JSON block
        json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
        if json_match:
            text = json_match.group(1)
        else:
            # Try to find anything that looks like JSON
            json_match = re.search(r'\{[^{}]*"next_action"[^{}]*\}', text, re.DOTALL)
            if json_match:
                text = json_match.group(0)

        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return [parsed]
        return parsed

    def tool_dispatch(self, action: str, inp: dict,
                      history: str, step: int) -> tuple[str, bool]:
        """Dispatch tool call to engine.

        Returns:
            (result_text, is_done)
        """
        if action == "final_answer":
            answer = inp.get("answer", inp.get("input", str(inp)))
            return str(answer), True

        if action == "error_missing_tool":
            required = inp.get("required_task", inp.get("input", "unknown"))
            return f"HỆ THỐNG DỪNG: Thiếu công cụ '{required}'", True

        # Inject chart_id for tools that need it
        if self._chart_id and action in (
            "analyze_palace_detail", "analyze_star_combinations",
            "analyze_star_strength", "analyze_five_elements",
            "analyze_period", "analyze_self", "analyze_search_terms",
            "get_chart_overview", "get_chart_json", "get_full_chart_text",
            "get_palace_detail",
        ):
            inp["chart_id"] = self._chart_id

        if hasattr(self.engine, action):
            tool_func = getattr(self.engine, action)
            try:
                result = tool_func(**inp)
                return str(result), False
            except Exception as e:
                return f"Lỗi thực thi '{action}': {e}", False
        else:
            return f"Lỗi: Engine không hỗ trợ tool '{action}'", False

    # ─── Main Loop ───

    def interpret(self, query: str, context: str = "", age: int = 0) -> str:
        """Luận giải lá số với sự hỗ trợ của LLM.

        Args:
            query: Câu hỏi hoặc yêu cầu luận giải.
            context: Ngữ cảnh bổ sung.
            age: Tuổi hiện tại (để phân tích đại hạn).

        Returns:
            Kết quả luận giải hoàn chỉnh.
        """
        if not self._chart_id:
            return "❌ Chưa có lá số. Hãy gọi `load_chart` trước."

        done = False
        history = ""
        action_counter = {}
        MAX_RETRIES = 3

        tool_descriptions = self.build_tool_descriptions()

        prompt_path = os.path.join(
            os.path.dirname(__file__), "prompts", "system_tuvi.md"
        )
        with open(prompt_path, encoding="utf-8") as f:
            template = f.read()
        system_prompt = template.replace("{tool_descriptions}", tool_descriptions)

        # Pre-compute chart data as JSON for LLM context
        chart_json = self.engine.get_chart_json(self._chart_id)
        chart_overview = self.engine.get_chart_overview(self._chart_id)

        for step in range(1, MAX_STEPS + 1):
            log.info(f"Step {step}/{MAX_STEPS}")

            user = f"""<query>{query}</query>
<chart_overview>
{chart_overview}
</chart_overview>
<chart_json>
{chart_json[:2000]}...
</chart_json>
<step>{step}/{MAX_STEPS}</step>
<age>{age}</age>
<context>{context}</context>
<history>
{history if history else "Chưa có hành động nào."}
</history>

<task>
Dựa vào chart_json và chart_overview, hãy luận giải lá số Tử Vi này.

QUY TẮC:
1. Chỉ gọi MỘT tool duy nhất mỗi bước.
2. Theo quy trình: tổng quan → cung Mệnh → bộ sao → các cung khác → ngũ hành → vận hạn → tra cứu thêm → kết luận.
3. Nếu muốn tra cứu thêm từ internet hoặc kho tàng sách vở, hãy dùng search_tuvi_knowledge, query_knowledge, hoặc compare_sources.
4. Khi đã có đủ thông tin, gọi final_answer với bản tổng hợp luận giải ĐẦY ĐỦ, CHI TIẾT.
5. KHÔNG gọi lại tool đã gọi thành công trừ khi thực sự cần.
</task>"""

            content, usage = self.call_llm(system_prompt, user)
            if not content:
                log.warning("LLM không phản hồi, tiếp tục...")
                continue

            log.info(f"LLM: {content[:200]}...")

            try:
                actions = self.parse_actions(content)
            except Exception as e:
                log.warning(f"Parse JSON lỗi: {e}")
                continue

            if isinstance(actions, dict):
                actions = [actions]

            for act in actions:
                action = act.get("next_action", "")
                inp = act.get("input", {})

                log.info(f"→ Tool: {action} | Input: {json.dumps(inp, ensure_ascii=False)[:100]}")

                result_text, is_done = self.tool_dispatch(action, inp, history, step)

                log.info(f"← Result: {result_text[:150]}...")

                # Check loop
                action_key = (action, frozenset(sorted(inp.items())))
                action_counter[action_key] = action_counter.get(action_key, 0) + 1
                if action_counter[action_key] >= MAX_RETRIES and "Lỗi" in result_text:
                    log.warning(f"Loop detected: {action}")
                    history += f"\n\n⚠️ Vòng lặp phát hiện ở '{action}'. Buộc dừng."
                    break

                if is_done:
                    log.info("✅ Hoàn thành luận giải!")
                    return result_text

                history += f"\n\n**Bước {step} - {action}**\nInput: {json.dumps(inp, ensure_ascii=False)}\nKết quả:\n{result_text[:2000]}"

                if action in ("analyze_self", "final_answer"):
                    done = is_done

            if done:
                break

        # Fallback: return whatever was generated
        return f"⚠️ Quá trình luận giải kết thúc sau {MAX_STEPS} bước.\n\nLịch sử:\n{history[:3000]}"


# ─── CLI Usage ───

def cli():
    """Giao diện dòng lệnh cho Tử Vi Agent."""
    agent = TuViAgent()

    print("=" * 60)
    print("🔮 AGENT LUẬN GIẢI LÁ SỐ TỬ VI 🔮")
    print("=" * 60)

    name = input("\n👤 Họ tên: ").strip()
    day = int(input("📅 Ngày sinh (Dương lịch): ").strip())
    month = int(input("📅 Tháng sinh: ").strip())
    year = int(input("📅 Năm sinh: ").strip())
    hour = int(input("🕐 Giờ sinh (0-23): ").strip())
    gender = input("⚤ Giới tính (nam/nữ): ").strip().lower()
    age_input = input("🎂 Tuổi hiện tại (Enter để bỏ qua): ").strip()
    age = int(age_input) if age_input.isdigit() else 0

    print("\n" + "─" * 60)
    print("Đang tạo lá số...")
    summary = agent.load_chart(day, month, year, hour, gender, name)
    print(summary)

    print("\n" + "─" * 60)
    print("🔄 Bắt đầu luận giải...\n")

    result = agent.interpret(
        query=f"Luận giải chi tiết lá số Tử Vi cho {name}",
        context=f"Người dùng muốn xem tổng quan vận mệnh, tập trung vào sự nghiệp, tài chính, và hôn nhân.",
        age=age,
    )

    print("\n" + "=" * 60)
    print("📋 KẾT QUẢ LUẬN GIẢI")
    print("=" * 60)
    print(result)

    # Also print full chart
    print("\n" + "=" * 60)
    print("📜 LÁ SỐ GỐC")
    print("=" * 60)
    print(agent.engine.get_full_chart_text(agent._chart_id))


if __name__ == "__main__":
    cli()
