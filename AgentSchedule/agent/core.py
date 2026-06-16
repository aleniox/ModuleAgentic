import re
import json
import asyncio
import config
from agent.llm import LLMClient
from tools.registry import registry
from logger import info, step, tool as tool_log, approval as approval_log, error as error_log

MAX_HISTORY_TURNS = 6
_SUMMARY_TURNS_TRIGGER = 8
_history = {}
_history_summary = {}

SYSTEM_PROMPT = """\
You are an AI Agent with access to tools. You help users by analyzing their requests and using the right tools.

RULES:
1. Always think step by step before acting
2. Choose the most appropriate tool for each step
3. Observe results and decide next action
4. When done, answer the user in Vietnamese
5. NEVER perform dangerous actions (write/delete file, execute code, modify schedule) without asking user first

AVAILABLE TOOLS:
{tools}

To use a tool, respond EXACTLY in this format:
ACTION: tool_name
INPUT: {{"key": "value", ...}}

When you are done, respond in this format:
FINAL: Your answer here

You MUST use the EXACT format above. Never add extra text before or after the action/final block."""


class Agent:
    def __init__(self, llm_client: LLMClient, user_id: int, on_ask_approval=None):
        self.llm = llm_client
        self.user_id = user_id
        self.on_ask_approval = on_ask_approval
        self.messages = []
        self.approval_pending_ref = {}

    async def _summarize_history(self, uid):
        conv_text = ""
        for msg in _history[uid]:
            role = "Nguoi dung" if msg["role"] == "user" else "Tro ly"
            conv_text += f"\n{role}: {msg['content'][:200]}"
        prompt = (
            f"Tom tat cuoc hoi thoai sau bang 1-2 cau (tieng Viet), giu lai thong tin quan trong:\n"
            f"{conv_text}\n\nTom tat:"
        )
        try:
            summary = await self.llm.chat([{"role": "system", "content": "Ban la tro ly tom tat hoai thoai."}, {"role": "user", "content": prompt}])
            summary = summary.strip().split("\n")[0][:300]
            _history_summary[uid] = summary
            _history[uid] = _history[uid][-_SUMMARY_TURNS_TRIGGER * 2:]
            info("HISTORY", f"Summary: {summary[:100]}")
        except Exception as e:
            error_log("HISTORY", f"Summarize failed: {e}")

    async def run(self, user_input: str, context: dict):
        system = SYSTEM_PROMPT.format(tools=registry.get_description())
        self.messages = [{"role": "system", "content": system}]

        uid = str(self.user_id)
        if uid in _history_summary:
            self.messages.append({"role": "system", "content": f"**Tom tat cuoc tro truyen:** {_history_summary[uid]}"})
        if uid in _history:
            self.messages.extend(_history[uid])
            step(self.user_id, f"Loaded {len(_history[uid])//2} turns from history + summary")

        self.messages.append({"role": "user", "content": user_input})
        self.approval_pending_ref = context.get("approval_pending_ref", {})
        step(self.user_id, f"Nhan yeu cau: {user_input[:60]}")

        for iteration in range(config.MAX_AGENT_ITERATIONS):
            step(self.user_id, f"LLM call {iteration+1}...")
            response = await self.llm.chat(self.messages)
            info("LLM", response[:200].replace("\n", "\\n"))
            self.messages.append({"role": "assistant", "content": response})

            parsed = self._parse(response)
            step(self.user_id, f"Parse: type={parsed['type']}")

            if parsed["type"] == "final":
                info("AGENT", f"Final response: {parsed['content'][:80]}")
                _history[str(self.user_id)] = _history.get(str(self.user_id), [])
                _history[str(self.user_id)].extend([
                    {"role": "user", "content": user_input},
                    {"role": "assistant", "content": parsed["content"]},
                ])
                total_turns = len(_history[str(self.user_id)]) // 2
                if total_turns > _SUMMARY_TURNS_TRIGGER:
                    await self._summarize_history(str(self.user_id))
                elif total_turns > MAX_HISTORY_TURNS:
                    _history[str(self.user_id)] = _history[str(self.user_id)][-(MAX_HISTORY_TURNS * 2):]
                return parsed["content"]

            if parsed["type"] == "action":
                tool_name = parsed["tool"]
                tool_input = parsed["input"]
                tool_obj = registry.get(tool_name)

                if not tool_obj:
                    obs = f"Khong tim thay cong cu: {tool_name}"
                    error_log("TOOL", f"Unknown tool: {tool_name}")
                else:
                    if tool_obj.requires_approval:
                        tool_log(tool_name, tool_input, "CAN XAC NHAN")
                        approved = await self._request_approval(tool_name, tool_input)
                        if not approved:
                            tool_log(tool_name, tool_input, "BI TU CHOI")
                            self.messages.append({
                                "role": "user",
                                "content": f"Tool {tool_name} bi tu choi. Hay tim cach khac hoac dung lai."
                            })
                            continue
                        tool_log(tool_name, tool_input, "DA XAC NHAN")

                    step(self.user_id, f"TOOL: {tool_name}({json.dumps(tool_input, ensure_ascii=False)[:100]})")
                    obs = await tool_obj.execute(**tool_input)
                    obs_str = str(obs)
                    if len(obs_str) > config.MAX_TOOL_OUTPUT_LENGTH:
                        obs_str = obs_str[:config.MAX_TOOL_OUTPUT_LENGTH] + "\n...(tron)>>"
                    preview = obs_str[:120].replace("\n", "\\n")
                    tool_log(tool_name, tool_input, f"OK ({len(obs_str)} bytes): {preview}")

                self.messages.append({"role": "user", "content": f"Observation: {obs_str}"})

        error_log("AGENT", "Het luot xu ly")

        return "Da dat gioi han so buoc xu ly."

    async def _request_approval(self, tool_name, tool_input):
        if self.on_ask_approval:
            msg = (
                f"[CAN XAC NHAN]\n"
                f"Tool: {tool_name}\n"
                f"Params: {json.dumps(tool_input, ensure_ascii=False)}\n\n"
                f"Tra loi: yes de tiep tuc, no de huy"
            )
            approval_log(self.user_id, f"Waiting for yes/no: {tool_name}")
            event = await self.on_ask_approval(self.user_id, msg)
            try:
                await asyncio.wait_for(event.wait(), timeout=120.0)
            except asyncio.TimeoutError:
                approval_log(self.user_id, "TIMEOUT - tu choi")
                pending = self.approval_pending_ref
                if pending:
                    pending.pop(self.user_id, None)
                return False
            pending = self.approval_pending_ref
            data = pending.pop(self.user_id, {}) if pending else {}
            result = data.get("approved", False)
            approval_log(self.user_id, f"Result: {'DA XAC NHAN' if result else 'BI TU CHOI'}")
            return result
        return False

    def _extract_json(self, text, start_pos):
        brace_start = text.find("{", start_pos)
        if brace_start == -1:
            return None
        depth = 0
        in_str = False
        escape = False
        for i in range(brace_start, len(text)):
            ch = text[i]
            if escape:
                escape = False
                continue
            if ch == "\\":
                escape = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[brace_start : i + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError:
                        pass
        return None

    def _parse(self, text):
        text_clean = text.strip()

        action_match = re.search(r"ACTION:\s*(\w+)", text_clean)
        final_match = re.search(r"FINAL:\s*(.*)", text_clean, re.DOTALL)

        input_match_pos = text_clean.find("INPUT:")
        parsed_input = None
        if input_match_pos != -1:
            parsed_input = self._extract_json(text_clean, input_match_pos + 6)

        if final_match and not action_match:
            return {"type": "final", "content": final_match.group(1).strip()}

        if action_match:
            action_input = parsed_input if parsed_input is not None else {}
            return {"type": "action", "tool": action_match.group(1), "input": action_input}

        if final_match:
            return {"type": "final", "content": final_match.group(1).strip()}

        return {"type": "final", "content": text_clean}
