"""Agent Tử Vi - Graph-based Astrology Interpretation Agent

Xây dựng hệ thống Graph với các Node chức năng (Nodes) đại diện cho các bước phân tích:
1. Node Overview (Tổng quan lá số)
2. Node Mệnh & Thân (Phân tích Cung Mệnh & Thân)
3. Node Bộ Sao & Tứ Hóa (Phân tích bộ sao đặc biệt, miếu hãm, Tứ Hóa)
4. Node Các Cung Chức Năng (Quan Lộc, Tài Bạch, Phu Thê, Thiên Di, Phúc Đức, Tật Ách...)
5. Node Ngũ Hành & Vận Hạn (Ngũ hành Mệnh/Cục, Đại hạn 10 năm theo tuổi)
6. Node Tri Thức Kinh Điển (Tra cứu sách vở Tử Vi & Phú tử vi)
7. Node Synthesizer (Tổng hợp tất cả các Note thành luận giải hoàn chỉnh)
"""

import sys
import io
import os
import json
import re
import inspect
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List, Callable

# UTF-8 Encoding cho Console Windows
try:
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

from dotenv import load_dotenv
import requests

from engine.astrology_engine import AstrologyEngine

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("tuvi_graph")

LLM_API = os.getenv("LLM_API_URL", "http://10.0.99.116:8070/v1/chat/completions")
LLM_MODEL = os.getenv("LLM_MODEL", "")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.2"))

SKIP_METHODS = {'__init__', 'create_chart', '_charts'}


# ─── Graph Node & Execution Engine ───

class GraphNode:
    """Đại diện cho một Node chức năng trong Graph Tử Vi."""
    def __init__(self, key: str, title: str, description: str, func: Callable):
        self.key = key
        self.title = title
        self.description = description
        self.func = func

    def execute(self, state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
        """Thực thi node và trả về ghi chú (Note)."""
        log.info(f"▶️ Executing Node [{self.key}]: {self.title}")
        return self.func(state, engine, agent)


class AstrologyGraphEngine:
    """Graph State Machine quản lý các Node và tổng hợp Note."""

    def __init__(self, agent: "TuViAgent"):
        self.agent = agent
        self.nodes: Dict[str, GraphNode] = {}
        self.execution_order: List[str] = []
        self._register_default_nodes()

    def add_node(self, key: str, title: str, description: str, func: Callable):
        """Thêm một Node vào Graph."""
        self.nodes[key] = GraphNode(key, title, description, func)
        if key not in self.execution_order:
            self.execution_order.append(key)

    def _register_default_nodes(self):
        """Đăng ký các Node chuẩn trong quy trình luận giải Tử Vi."""
        self.add_node(
            "overview",
            "Tổng Quan Lá Số",
            "Trích xuất Tứ trụ, Âm Dương, Ngũ Hành Cục, Cung Mệnh & Thân",
            node_overview
        )
        self.add_node(
            "menh_than",
            "Luận Giải Cung Mệnh & Thân",
            "Phân tích chính tinh, phụ tinh, cường độ miếu hãm tại Cung Mệnh và Cung Thân",
            node_menh_than
        )
        self.add_node(
            "star_combinations",
            "Phân Tích Các Bộ Sao & Tứ Hóa",
            "Đánh giá các cách cục (Sát Phá Lang, Tử Phủ Vũ Tướng...) và ảnh hưởng Tứ Hóa",
            node_star_combinations
        )
        self.add_node(
            "phi_hoa",
            "Phân Tích Phi Hóa Tứ Hóa",
            "Phân tích Can Cung Phi Hóa Lộc, Quyền, Khoa, Kỵ, Tự Hóa và Xung chiếu",
            node_phi_hoa
        )
        self.add_node(
            "palaces",
            "Luận Giải Các Cung Chức Năng",
            "Phân tích Quan Lộc, Tài Bạch, Phu Thê, Thiên Di, Phúc Đức, Tật Ách...",
            node_palaces
        )
        self.add_node(
            "elements_period",
            "Phân Tích Ngũ Hành & Vận Hạn",
            "Đánh giá tương sinh tương khắc Mệnh vs Cục và Đại hạn 10 năm theo tuổi",
            node_elements_period
        )
        self.add_node(
            "knowledge",
            "Tra Cứu Tri Thức Kinh Điển & Sách Vở",
            "Đối chiếu các câu phú Tử Vi, tra cứu từ điển và điển tích kinh điển",
            node_knowledge
        )
        self.add_node(
            "synthesizer",
            "Tổng Hợp Luận Giải (Synthesizer)",
            "Tổng hợp tất cả Note thu thập được để trả lời câu hỏi hoàn chỉnh",
            node_synthesizer
        )

    def run(self, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        """Chạy toàn bộ Graph theo thứ tự các Node."""
        state = dict(initial_state)
        state.setdefault("notes", {})
        state.setdefault("logs", [])

        log.info("🌐 === BẮT ĐẦU CHẠY ASTROLOGY GRAPH ===")

        for key in self.execution_order:
            node = self.nodes[key]
            start_time = datetime.now()
            try:
                note_content = node.execute(state, self.agent.engine, self.agent)
                state["notes"][key] = note_content
                duration = (datetime.now() - start_time).total_seconds()
                log.info(f"✅ Completed Node [{key}] in {duration:.2f}s | Note size: {len(note_content)} chars")
                state["logs"].append({
                    "node": key,
                    "status": "success",
                    "duration": duration,
                    "summary": note_content[:150] + "..." if len(note_content) > 150 else note_content
                })
            except Exception as e:
                log.error(f"❌ Failed Node [{key}]: {e}")
                err_msg = f"Lỗi thực thi Node {key}: {e}"
                state["notes"][key] = err_msg
                state["logs"].append({"node": key, "status": "error", "error": str(e)})

        log.info("🏁 === HOÀN THÀNH TOÀN BỘ GRAPH ===")
        return state

    def to_mermaid(self) -> str:
        """Sinh chuỗi Mermaid Markdown diagram cho Graph."""
        lines = ["graph TD"]
        lines.append("    IN[Lá Số Tử Vi Gốc] --> N_overview[1. Node Overview]")
        lines.append("    N_overview -->|Note: overview| N_menh_than[2. Node Mệnh & Thân]")
        lines.append("    N_menh_than -->|Note: menh_than| N_star_combinations[3. Node Bộ Sao & Tứ Hóa]")
        lines.append("    N_star_combinations -->|Note: star_combinations| N_phi_hoa[4. Node Phi Hóa Tứ Hóa]")
        lines.append("    N_phi_hoa -->|Note: phi_hoa| N_palaces[5. Node Cung Chức Năng]")
        lines.append("    N_palaces -->|Note: palaces| N_elements_period[6. Node Ngũ Hành & Vận Hạn]")
        lines.append("    N_elements_period -->|Note: elements_period| N_knowledge[7. Node Tri Thức Kinh Điển]")
        lines.append("    N_knowledge -->|Note: knowledge| N_synthesizer[8. Node Synthesizer]")
        lines.append("    N_synthesizer --> OUT[Bài Luận Giải Hoàn Chỉnh]")
        return "\n".join(lines)

    def draw_graph(self, figsize=(16, 4), save_path=None):
        """Vẽ sơ đồ Graph bằng NetworkX và Matplotlib."""
        try:
            import networkx as nx
            import matplotlib.pyplot as plt

            G = nx.DiGraph()
            labels = {}
            node_colors = []

            for i, key in enumerate(self.execution_order):
                node = self.nodes[key]
                G.add_node(key)
                labels[key] = f"{i+1}. {node.title}\n[{key}]"
                if key == "synthesizer":
                    node_colors.append("#FF9800")
                elif key == "overview":
                    node_colors.append("#4CAF50")
                elif key == "phi_hoa":
                    node_colors.append("#9C27B0")
                else:
                    node_colors.append("#2196F3")

            for i in range(len(self.execution_order) - 1):
                G.add_edge(self.execution_order[i], self.execution_order[i+1])

            plt.figure(figsize=figsize, dpi=120)
            pos = {
                "overview": (0, 0),
                "menh_than": (2, 0),
                "star_combinations": (4, 0),
                "phi_hoa": (6, 0),
                "palaces": (8, 0),
                "elements_period": (10, 0),
                "knowledge": (12, 0),
                "synthesizer": (14, 0),
            }

            nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=3000, node_shape="s", alpha=0.9)
            nx.draw_networkx_labels(G, pos, labels=labels, font_size=7, font_color="white", font_weight="bold")
            nx.draw_networkx_edges(G, pos, arrowstyle="->", arrowsize=16, edge_color="#757575", width=2)

            plt.title("ASTROLOGY GRAPH ENGINE - PIPELINE NODE ARCHITECTURE WITH PHI HÓA", fontsize=11, fontweight="bold", pad=15)
            plt.axis("off")
            plt.tight_layout()

            if save_path:
                plt.savefig(save_path, bbox_inches="tight")
            plt.show()
        except Exception as e:
            print(f"Lỗi khi vẽ Graph bằng Matplotlib: {e}")

    def display_mermaid(self):
        """Hiển thị sơ đồ Mermaid trực tiếp trong Jupyter Notebook."""
        try:
            from IPython.display import HTML, display
            mermaid_code = self.to_mermaid()
            html = f"""
            <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
            <script>mermaid.initialize({{startOnLoad:true}});</script>
            <div class="mermaid">
            {mermaid_code}
            </div>
            """
            display(HTML(html))
        except Exception as e:
            print(f"Không thể hiển thị Mermaid: {e}")


# ─── Node Implementations ───

def node_overview(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 1: Thu thập thông tin tổng quan lá số."""
    chart_id = state["chart_id"]
    overview_text = engine.get_chart_overview(chart_id)
    chart_json = json.loads(engine.get_chart_json(chart_id))

    note = f"### 1. Thông Tin Tổng Quan Lá Số\n"
    note += f"{overview_text}\n\n"
    note += f"- **Cung Mệnh**: {chart_json.get('soul_palace', {}).get('name', 'N/A')}\n"
    note += f"- **Cung Thân**: {chart_json.get('body_palace', {}).get('name', 'N/A')}\n"
    note += f"- **Tứ Trụ**: {chart_json.get('four_pillars', 'N/A')}\n"
    note += f"- **Ngũ Hành Cục**: {chart_json.get('five_elements_class', 'N/A')}\n"
    return note


def node_menh_than(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 2: Luận giải Cung Mệnh và Thân."""
    chart_id = state["chart_id"]
    menh_detail = engine.analyze_palace_detail(chart_id, "Mệnh")
    than_detail = engine.analyze_palace_detail(chart_id, "Thân")
    strength = engine.analyze_star_strength(chart_id)
    thai_tue_menh = engine.analyze_vong_thai_tue(chart_id, "Mệnh")

    note = "### 2. Phân Tích Cung Mệnh & Cung Thân\n"
    note += f"**[Luận giải Cung Mệnh]**:\n{menh_detail}\n\n"
    note += f"**[Phân Tích Thế Đứng Vòng Thái Tuế Cung Mệnh]**:\n{thai_tue_menh}\n\n"
    if "Không tìm thấy" not in than_detail and than_detail != menh_detail:
        note += f"**[Luận giải Cung Thân]**:\n{than_detail}\n\n"
    note += f"**[Cường Độ Miếu Hãm Các Sao]**:\n{strength}\n"
    return note


def node_star_combinations(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 3: Phân tích các bộ sao đặc biệt và Tứ Hóa."""
    chart_id = state["chart_id"]
    combos = engine.analyze_star_combinations(chart_id)

    note = "### 3. Phân Tích Bộ Sao & Tứ Hóa\n"
    note += f"{combos}\n"
    return note


def node_phi_hoa(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node Phân Tích Phi Hóa Tứ Hóa từ Mệnh, Quan Lộc, Tài Bạch và Bảng Phi Hóa 12 Cung."""
    chart_id = state["chart_id"]

    note = "### 4. Phân Tích Phi Hóa Tứ Hóa (Flying Star Transformations)\n"

    # Phi hóa từ Mệnh
    menh_phi = engine.analyze_phi_hoa(chart_id, "Mệnh")
    note += f"**[Phi Hóa Tứ Hóa từ Cung Mệnh]**:\n{menh_phi}\n\n"

    # Phi hóa từ Quan Lộc
    quan_phi = engine.analyze_phi_hoa(chart_id, "Quan Lộc")
    if "Không tìm thấy" not in quan_phi:
        note += f"**[Phi Hóa Tứ Hóa từ Cung Quan Lộc]**:\n{quan_phi}\n\n"

    # Phi hóa từ Tài Bạch
    tai_phi = engine.analyze_phi_hoa(chart_id, "Tài Bạch")
    if "Không tìm thấy" not in tai_phi:
        note += f"**[Phi Hóa Tứ Hóa từ Cung Tài Bạch]**:\n{tai_phi}\n\n"

    # Bảng Ma Trận Phi Hóa Toàn Lá Số
    full_table = engine.analyze_full_phi_hoa_table(chart_id)
    note += f"**[Ma Trận Phi Hóa Tứ Hóa 12 Cung]**:\n{full_table}\n"
    return note


def node_palaces(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 4: Luận giải các cung chức năng quan trọng."""
    chart_id = state["chart_id"]
    palaces_to_check = ["Quan Lộc", "Tài Bạch", "Phu Thê", "Thiên Di", "Phúc Đức", "Tật Ách"]
    results = []

    for p in palaces_to_check:
        res = engine.analyze_palace_detail(chart_id, p)
        if "Không tìm thấy" not in res:
            results.append(f"#### Cung {p}:\n{res}")

    note = "### 4. Luận Giải Các Cung Chức Năng\n"
    note += "\n\n".join(results) + "\n"
    return note


def node_elements_period(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 5: Luận giải Ngũ hành và Đại hạn/Tiểu hạn."""
    chart_id = state["chart_id"]
    age = state.get("age", 0)

    five_elem = engine.analyze_five_elements(chart_id)
    period_info = engine.analyze_period(chart_id, age) if age > 0 else "Chưa nhập tuổi để tính đại hạn cụ thể."

    note = "### 5. Phân Tích Ngũ Hành & Vận Hạn\n"
    note += f"**[Tương Sinh Tương Khắc Ngũ Hành]**:\n{five_elem}\n\n"
    note += f"**[Đại Hạn / Vận Hạn (Tuổi {age if age > 0 else 'N/A'})]**:\n{period_info}\n"
    return note


def node_knowledge(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 6: Tra cứu kiến thức sách vở & điển tích liên quan."""
    chart_id = state["chart_id"]
    search_terms = engine.analyze_search_terms(chart_id)

    # Tra cứu tri thức kinh điển dựa trên search terms
    kb_notes = []
    for line in search_terms.splitlines():
        line_clean = line.strip("- *`")
        if line_clean:
            kb_res = engine.query_knowledge(line_clean)
            if "Không tìm thấy" not in kb_res:
                kb_notes.append(f"**Về `{line_clean}`**:\n{kb_res}")

    if not kb_notes:
        # Fallback to general rules
        kb_notes.append(engine.query_knowledge("tu_vi_tinh_he"))
        kb_notes.append(engine.query_knowledge("cach_cuc_dac_biet"))

    note = "### 6. Tri Thức Kinh Điển & Phú Tử Vi\n"
    note += f"**[Từ khóa tra cứu phát hiện]**:\n{search_terms}\n\n"
    note += f"**[Trích dẫn điển tích Tử Vi]**:\n" + "\n\n".join(kb_notes[:3]) + "\n"
    return note


def node_synthesizer(state: Dict[str, Any], engine: AstrologyEngine, agent: "TuViAgent") -> str:
    """Node 7: Synthesizer Node - Tổng hợp toàn bộ các Note thành bài trả lời hoàn chỉnh."""
    notes = state.get("notes", {})
    query = state.get("query", "Luận giải tổng quan lá số Tử Vi")
    context = state.get("context", "")

    # Tổng hợp danh sách các note
    all_notes_text = ""
    for key, note_content in notes.items():
        if key == "synthesizer":
            continue
        all_notes_text += f"\n\n========================================\n{note_content}\n"

    # Tải system prompt cho Graph Synthesizer
    prompt_path = os.path.join(
        os.path.dirname(__file__), "prompts", "system_tuvi_graph.md"
    )
    if os.path.exists(prompt_path):
        with open(prompt_path, encoding="utf-8") as f:
            system_prompt = f.read()
    else:
        system_prompt = "Bạn là chuyên gia Tử Vi. Hãy tổng hợp các ghi chú sau thành bài luận giải chi tiết."

    user_prompt = f"""<user_query>{query}</user_query>
<context>{context}</context>

<collected_notes>
{all_notes_text}
</collected_notes>

<task>
Dựa vào tất cả các Ghi Chú (Notes) được trích xuất từ các Node ở trên, hãy viết một bài luận giải Tử Vi chuyên sâu, mạch lạc, hấp dẫn và trả lời chi tiết cho yêu cầu của người dùng.
- Trình bày bài viết theo từng phần rõ ràng.
- Giải thích thấu đáo các cách cục, cung Mệnh, Thân, các cung chức năng, ngũ hành và vận hạn.
- Đưa ra lời khuyên ứng xử và cải thiện vận mệnh thực tế.
</task>"""

    log.info("🤖 Calling LLM Synthesizer...")
    answer, usage = agent.call_llm(system_prompt, user_prompt)

    if not answer:
        log.warning("⚠️ LLM Synthesizer không phản hồi, dùng fallback ghép Note.")
        answer = f"## KẾT QUẢ LUẬN GIẢI TỔNG HỢP (FALLBACK GRAPH)\n\n" + all_notes_text

    state["final_answer"] = answer
    return answer


# ─── TuViAgent (Graph Edition) ───

class TuViAgent:
    """LLM Agent for Tử Vi interpretation built on Graph Architecture."""

    def __init__(self):
        self.engine = AstrologyEngine()
        self._chart_id: Optional[str] = None
        self._chart_data: Optional[dict] = None
        self.graph = AstrologyGraphEngine(self)
        self.last_state: Optional[Dict[str, Any]] = None

    # ─── Chart Management ───

    def load_chart(self, day: int, month: int, year: int, hour: int,
                   gender: str, name: str = "") -> str:
        """Tạo lá số và lưu vào agent."""
        self._chart_id = self.engine.create_chart(
            day=day, month=month, year=year,
            hour=hour, gender=gender, name=name
        )
        chart_json = self.engine.get_chart_json(self._chart_id)
        self._chart_data = json.loads(chart_json)
        overview = self.engine.get_chart_overview(self._chart_id)
        return f"✅ Đã tạo lá số thành công cho {name or '(chưa có tên)'}\n{overview}"

    def get_chart_summary(self) -> str:
        """Lấy thông tin tóm tắt lá số."""
        if not self._chart_id:
            return "Chưa có lá số."
        return self.engine.get_chart_overview(self._chart_id)

    # ─── Tool Building (Keep for compatibility) ───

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

    # ─── Graph Execution Entry ───

    def interpret(self, query: str, context: str = "", age: int = 0) -> str:
        """Luận giải lá số thông qua Graph Execution Framework."""
        if not self._chart_id:
            return "❌ Chưa có lá số. Hãy gọi `load_chart` trước."

        # In & Log lá số Tử Vi gốc trước khi luận giải
        full_chart_text = self.engine.get_full_chart_text(self._chart_id)
        log.info("📜 === NỘI DUNG LÁ SỐ TỬ VI GỐC ===")
        print("\n" + "=" * 65)
        print("📜 LÁ SỐ TỬ VI GỐC (ĐẦY ĐỦ 12 CUNG & VÒNG TRÀNG SINH)")
        print("=" * 65)
        print(full_chart_text)
        print("=" * 65 + "\n")

        initial_state = {
            "query": query,
            "context": context,
            "age": age,
            "chart_id": self._chart_id,
            "chart_data": self._chart_data,
            "full_chart_text": full_chart_text,
        }

        # Chạy Graph
        final_state = self.graph.run(initial_state)
        self.last_state = final_state

        return final_state.get("final_answer", "Không tạo được bài luận giải.")

    def get_notes(self) -> Dict[str, str]:
        """Lấy tất cả các Note thu thập được từ lần chạy Graph gần nhất."""
        if self.last_state:
            return self.last_state.get("notes", {})
        return {}


# ─── CLI Usage ───

def cli():
    """Giao diện dòng lệnh cho Graph Tử Vi Agent."""
    agent = TuViAgent()

    print("=" * 65)
    print("🔮 ASTROLOGY GRAPH AGENT - LUẬN GIẢI LÁ SỐ TỬ VI THEO NODE 🔮")
    print("=" * 65)

    name = input("\n👤 Họ tên: ").strip()
    day = int(input("📅 Ngày sinh (Dương lịch): ").strip())
    month = int(input("📅 Tháng sinh: ").strip())
    year = int(input("📅 Năm sinh: ").strip())
    hour = int(input("🕐 Giờ sinh (0-23): ").strip())
    gender = input("⚤ Giới tính (nam/nữ): ").strip().lower()
    age_input = input("🎂 Tuổi hiện tại (Enter để bỏ qua): ").strip()
    age = int(age_input) if age_input.isdigit() else 0

    print("\n" + "─" * 65)
    print("⚙️ Đang tạo lá số Tử Vi...")
    summary = agent.load_chart(day, month, year, hour, gender, name)
    print(summary)

    print("\n" + "─" * 65)
    print("🌐 BẮT ĐẦU CHẠY GRAPH VỚI CÁC NODE PHÂN TÍCH & TỔNG HỢP...\n")

    result = agent.interpret(
        query=f"Luận giải chi tiết lá số Tử Vi cho {name}",
        context=f"Người dùng muốn xem tổng quan vận mệnh, tập trung vào sự nghiệp, tài chính và hôn nhân.",
        age=age,
    )

    print("\n" + "=" * 65)
    print("📋 KẾT QUẢ LUẬN GIẢI (SYNTHESIZED ANSWER)")
    print("=" * 65)
    print(result)

    # Hiển thị tóm tắt các Note đã tạo trong Graph
    notes = agent.get_notes()
    print("\n" + "=" * 65)
    print(f"📝 TỔNG HỢP CÁC NOTE TRONG GRAPH ({len(notes)} Notes)")
    print("=" * 65)
    for key, note_content in notes.items():
        if key == "synthesizer":
            continue
        print(f"📌 [Note: {key.upper()}]: {len(note_content)} ký tự")


if __name__ == "__main__":
    cli()
