import json
from dataclasses import dataclass, field
from iztro_py import astro

# ---- Từ điển dịch ----
VIETNAMESE_STARS_DICT = {
    "天德": "Thiên Đức", "天使": "Thiên Sử", "天喜": "Thiên Hỷ", "解神": "Giải Thần",
    "截路": "Triệt", "寡宿": "Quả Tú", "凤阁": "Phượng Các", "封诰": "Phong Cáo",
    "天福": "Thiên Phúc", "空亡": "Không Vong", "年解": "Niên Giải", "咸池": "Hàm Trì",
    "天厨": "Thiên Trù", "天月": "Thiên Nguyệt", "天空": "Thiên Không", "天刑": "Thiên Hình",
    "三台": "Tam Thai", "八座": "Bát Tọa", "天寿": "Thiên Thọ", "蜚廉": "Phi Liêm",
    "天巫": "Thiên Vu", "孤辰": "Cô Thần", "阴煞": "Âm Sát", "龙池": "Long Trì",
    "台辅": "Đài Phụ", "天官": "Thiên Quan", "旬空": "Tuần Không", "破碎": "Phá Toái",
    "红鸾": "Hồng Loan", "天姚": "Thiên Diêu", "月德": "Nguyệt Đức", "天虚": "Thiên Hư",
    "恩光": "Ân Quang", "天贵": "Thiên Quý", "天才": "Thiên Tài", "华盖": "Hoa Cái",
    "天哭": "Thiên Khốc", "天伤": "Thiên Thương",
}

MUTAGEN_DICT = {"禄": "Hóa Lộc", "权": "Hóa Quyền", "科": "Hóa Khoa", "忌": "Hóa Kỵ"}
CUC_DICT = {"水二局": "Thủy Nhị Cục", "木三局": "Mộc Tam Cục", "金四局": "Kim Tứ Cục",
            "土五局": "Thổ Ngũ Cục", "火六局": "Hỏa Lục Cục"}
CAN_VI = {"甲": "Giáp", "乙": "Ất", "丙": "Bính", "丁": "Đinh", "戊": "Mậu",
          "己": "Kỷ", "庚": "Canh", "辛": "Tân", "壬": "Nhâm", "癸": "Quý"}
CHI_VI = {"子": "Tý", "丑": "Sửu", "寅": "Dần", "卯": "Mão", "辰": "Thìn",
          "巳": "Tỵ", "午": "Ngọ", "未": "Mùi", "申": "Thân", "酉": "Dậu",
          "戌": "Tuất", "亥": "Hợi"}

_HOUR_MAP = {
    0: "Tý", 1: "Sửu", 2: "Sửu", 3: "Dần", 4: "Dần",
    5: "Mão", 6: "Mão", 7: "Thìn", 8: "Thìn",
    9: "Tỵ", 10: "Tỵ", 11: "Ngọ", 12: "Ngọ",
    13: "Mùi", 14: "Mùi", 15: "Thân", 16: "Thân",
    17: "Dậu", 18: "Dậu", 19: "Tuất", 20: "Tuất",
    21: "Hợi", 22: "Hợi", 23: "Tý",
}

_HOUR_NAMES = ["Tý", "Sửu", "Dần", "Mão", "Thìn", "Tỵ",
               "Ngọ", "Mùi", "Thân", "Dậu", "Tuất", "Hợi"]

CHANGSHENG_DICT = {
    '长生': 'Tràng Sinh', '長生': 'Tràng Sinh',
    '沐浴': 'Mộc Dục',
    '冠带': 'Quan Đới', '冠帶': 'Quan Đới',
    '临官': 'Lâm Quan', '臨官': 'Lâm Quan',
    '帝旺': 'Đế Vượng',
    '衰': 'Suy',
    '病': 'Bệnh',
    '死': 'Tử',
    '墓': 'Mộ',
    '绝': 'Tuyệt', '絕': 'Tuyệt',
    '胎': 'Thai',
    '养': 'Dưỡng', '養': 'Dưỡng',
}

SUIQIAN_DICT = {
    '岁建': 'Thái Tuế', '歲建': 'Thái Tuế',
    '晦气': 'Thiếu Dương', '晦氣': 'Thiếu Dương',
    '丧门': 'Tang Môn', '喪門': 'Tang Môn',
    '贯索': 'Thiếu Âm', '貫索': 'Thiếu Âm',
    '官符': 'Quan Phù',
    '小耗': 'Tử Phù',
    '大耗': 'Tuế Phá',
    '龙德': 'Long Đức', '龍德': 'Long Đức',
    '白虎': 'Bạch Hổ',
    '天德': 'Phúc Đức',
    '吊客': 'Điếu Khách',
    '病符': 'Trực Phù',
}


def _hour_to_time_index(h: int) -> int:
    """24h (0-23) → time_index (0-11) cho iztro-py.
       0=Tý(23-0h), 1=Sửu(1-2h), 2=Dần(3-4h)... 11=Hợi(21-22h)"""
    return ((h + 1) % 24) // 2


def _translate_canchi(text: str) -> str:
    """Dịch Can Chi từ chữ Trung sang Việt: 辛巳 → Tân Tỵ"""
    result = ""
    for i, ch in enumerate(text):
        result += CAN_VI.get(ch, CHI_VI.get(ch, ch))
        if i % 2 == 0:
            result += " "
    return result.strip()


def _get_vi_name(star):
    name = star.translate_name()
    return VIETNAMESE_STARS_DICT.get(name, name)


def _fmt_star(star):
    name = _get_vi_name(star)
    if star.mutagen:
        name += f" [{MUTAGEN_DICT.get(star.mutagen, star.mutagen)}]"
    return {"name": name, "brightness": star.translate_brightness(), "type": star.type}


# ---- Model lưu trữ ----
@dataclass
class ChartData:
    name: str = ""
    solar_date: str = ""
    hour_name: str = ""
    gender: str = ""
    four_pillars: str = ""
    five_elements_class: str = ""
    soul_palace: dict = field(default_factory=dict)
    body_palace: dict = field(default_factory=dict)
    palaces: list = field(default_factory=list)


class AstrologyEngine:
    def __init__(self):
        self._charts: dict[str, ChartData] = {}

    def create_chart(self, day: int, month: int, year: int, hour: int,
                     gender: str, name: str = "") -> str:
        gender_clean = gender.lower()
        gender_norm = "男" if gender_clean in ("nam", "male", "m", "1") else "女"

        time_index = _hour_to_time_index(hour)
        raw = astro.by_solar(f"{year}-{month:02d}-{day:02d}", time_index,
                             gender_norm, language='vi-VN')

        # Dịch Tứ trụ
        cc_raw = getattr(raw, 'chinese_date', '')
        parts = cc_raw.split()
        four_pillars_vi = " - ".join(_translate_canchi(p) for p in parts)

        # Dịch Cục
        cuc_raw = getattr(raw, 'five_elements_class', '')
        cuc_vi = CUC_DICT.get(cuc_raw, cuc_raw)

        cd = ChartData(
            name=name,
            solar_date=f"{day:02d}/{month:02d}/{year}",
            hour_name=_HOUR_MAP.get(hour, f"Giờ thứ {hour}"),
            gender="Nam" if gender_norm == "男" else "Nữ",
            four_pillars=four_pillars_vi,
            five_elements_class=cuc_vi,
        )

        # 12 cung
        for p in raw.palaces:
            pname = p.translate_name().replace(" Cung", "")
            major = [_fmt_star(s) for s in p.major_stars if s.type == 'major']
            non_major = [_fmt_star(s) for s in p.major_stars if s.type != 'major']
            minor = [_fmt_star(s) for s in (list(p.minor_stars) + list(p.adjective_stars))]
            cs_raw = getattr(p, 'changsheng12', '')
            cs_vi = CHANGSHENG_DICT.get(cs_raw, cs_raw)
            sq_raw = getattr(p, 'suiqian12', '')
            sq_vi = SUIQIAN_DICT.get(sq_raw, sq_raw)

            cd.palaces.append({
                "index": p.index,
                "name": pname,
                "heavenly_stem": p.translate_heavenly_stem(),
                "earthly_branch": p.translate_earthly_branch(),
                "major_stars": major,
                "other_major_stars": non_major,
                "minor_stars": minor,
                "changsheng_star": cs_vi,
                "thai_tue_star": sq_vi,
            })

        # Mệnh + Thân
        soul = raw.get_soul_palace()
        body = raw.get_body_palace()
        if soul:
            cd.soul_palace = {"name": soul.translate_name().replace(" Cung", ""), "index": soul.index}
        if body:
            cd.body_palace = {"name": body.translate_name().replace(" Cung", ""), "index": body.index}

        chart_id = f"chart_{len(self._charts)}"
        self._charts[chart_id] = cd
        return chart_id

    def get_chart_overview(self, chart_id: str) -> str:
        cd = self._charts[chart_id]
        lines = [
            f"Họ tên: {cd.name or '(chưa có)'}",
            f"Giới tính: {cd.gender}",
            f"Sinh: {cd.solar_date} - Giờ {cd.hour_name}",
            f"Tứ trụ: {cd.four_pillars}",
            f"Cục: {cd.five_elements_class}",
            f"Mệnh: {cd.soul_palace.get('name', '?')}",
            f"Thân: {cd.body_palace.get('name', '?')}",
        ]
        return "\n".join(lines)

    def get_palace_detail(self, chart_id: str, palace_name: str) -> str:
        cd = self._charts[chart_id]
        for p in cd.palaces:
            if p['name'].lower() == palace_name.lower().strip():
                lines = [f"=== {p['name']} ({p['heavenly_stem']} {p['earthly_branch']}) ==="]
                if p.get('changsheng_star'):
                    lines.append(f"  Vòng Tràng Sinh: {p['changsheng_star']}")
                if p.get('thai_tue_star'):
                    lines.append(f"  Vòng Thái Tuế: {p['thai_tue_star']}")
                if p['major_stars']:
                    lines.append("  Chính tinh: " + ", ".join(
                        f"{s['name']}({s['brightness']})" for s in p['major_stars']
                    ))
                else:
                    lines.append("  Chính tinh: Vô chính diệu")
                if p['other_major_stars']:
                    lines.append("  (Lộc Tồn/Thiên Mã): " + ", ".join(
                        s['name'] for s in p['other_major_stars']
                    ))
                if p['minor_stars']:
                    lines.append("  Phụ tinh: " + ", ".join(s['name'] for s in p['minor_stars']))
                return "\n".join(lines)
        return f"Không tìm thấy cung '{palace_name}'."

    def get_full_chart_text(self, chart_id: str) -> str:
        cd = self._charts[chart_id]
        lines = ["========== LÁ SỐ TỬ VI ==========",
                 self.get_chart_overview(chart_id), ""]
        for p in cd.palaces:
            lines.append(self.get_palace_detail(chart_id, p['name']))
            lines.append("")
        return "\n".join(lines)

    def get_chart_json(self, chart_id: str) -> str:
        cd = self._charts[chart_id]
        return json.dumps({
            "name": cd.name, "solar_date": cd.solar_date, "hour_name": cd.hour_name,
            "gender": cd.gender, "four_pillars": cd.four_pillars,
            "five_elements_class": cd.five_elements_class,
            "soul_palace": cd.soul_palace, "body_palace": cd.body_palace,
            "palaces": cd.palaces,
        }, ensure_ascii=False, indent=2)

    # ────────────── Interpretation tools (proxy to astrology_tool) ──────────────

    def analyze_palace_detail(self, chart_id: str, palace_name: str = "Mệnh") -> str:
        """Phân tích chi tiết một cung (Mệnh/Phu Thê/Tài Bạch/...) trên lá số."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_palace_detail as _tool
        return _tool(cd_dict, palace_name)

    def analyze_tam_phuong_tu_chinh(self, chart_id: str, palace_name: str = "Mệnh") -> str:
        """Phân tích Tam Phương Tứ Chính (Tọa thủ, Đối cung chính chiếu, Tam hợp)."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_tam_phuong_tu_chinh as _tool
        return _tool(cd_dict, palace_name)

    def analyze_giap_cung_nhi_hop_luc_hai(self, chart_id: str, palace_name: str = "Mệnh") -> str:
        """Phân tích quan hệ Giáp Cung, Nhị Hợp và Lục Hại."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_giap_cung_nhi_hop_luc_hai as _tool
        return _tool(cd_dict, palace_name)

    def analyze_vong_thai_tue(self, chart_id: str, palace_name: str = "Mệnh") -> str:
        """Phân tích vị trí thế đứng Vòng Thái Tuế cho một cung (Thái Tuế-Quan Phù-Bạch Hổ, Tuế Phá...)."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_vong_thai_tue as _tool
        return _tool(cd_dict, palace_name)

    def analyze_phi_hoa(self, chart_id: str, palace_name: str = "Mệnh") -> str:
        """Phân tích Phi Hóa Tứ Hóa xuất phát từ một cung (ví dụ Mệnh, Quan Lộc, Tài Bạch...)."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_phi_hoa as _tool
        return _tool(cd_dict, palace_name)

    def analyze_full_phi_hoa_table(self, chart_id: str) -> str:
        """Tổng hợp ma trận Phi Hóa Tứ Hóa toàn bộ 12 cung."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_full_phi_hoa_table as _tool
        return _tool(cd_dict)

    def analyze_star_combinations(self, chart_id: str) -> str:
        """Phân tích các bộ sao và tương tác giữa các sao."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_star_combinations as _tool
        return _tool(cd_dict)

    def analyze_star_strength(self, chart_id: str) -> str:
        """Phân tích cường độ sao (miếu/vượng/đắc/hãm)."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_star_strength as _tool
        return _tool(cd_dict)

    def analyze_five_elements(self, chart_id: str) -> str:
        """Phân tích ngũ hành (Cục và tương sinh tương khắc với Mệnh)."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_five_elements as _tool
        return _tool(cd_dict)

    def analyze_period(self, chart_id: str, age: int = 30) -> str:
        """Phân tích đại hạn (vận 10 năm) dựa trên tuổi."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_period as _tool
        return _tool(cd_dict, age)

    def analyze_self(self, chart_id: str) -> str:
        """Tổng hợp phân tích toàn diện lá số (Mệnh, Tứ Hóa, Cục, Bộ sao...)."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_self as _tool
        return _tool(cd_dict)

    def analyze_search_terms(self, chart_id: str) -> str:
        """Tạo từ khóa tìm kiếm internet từ lá số."""
        cd_dict = json.loads(self.get_chart_json(chart_id))
        from .astrology_tool import analyze_search_terms as _tool
        return _tool(cd_dict)

    # ────────────── Web Search ──────────────

    def search_tuvi_knowledge(self, query: str) -> str:
        """Tra cứu kiến thức Tử Vi trên internet (từ khóa bất kỳ)."""
        from .web_search import WebSearchEngine
        engine = WebSearchEngine()
        return engine.search_tuvi_knowledge(query)

    def fetch_tuvi_source(self, source_name: str, star_name: str) -> str:
        """Tìm kiếm thông tin về một sao từ các nguồn Tử Vi uy tín."""
        from .web_search import WebSearchEngine
        engine = WebSearchEngine()
        return engine.fetch_tuvi_source(source_name, star_name)

    # ────────────── Knowledge Base ──────────────

    def query_knowledge(self, topic: str) -> str:
        """Tra cứu kiến thức từ kho tàng sách vở (từ điển tử vi, sách kinh điển)."""
        from .knowledge_base import KnowledgeBase
        kb = KnowledgeBase()
        return kb.query(topic)

    def add_knowledge(self, topic: str, content: str) -> str:
        """Thêm kiến thức mới vào kho tàng (từ sách hoặc người dùng)."""
        from .knowledge_base import KnowledgeBase
        kb = KnowledgeBase()
        return kb.add_knowledge(topic, content)

    def compare_sources(self, star_name: str) -> str:
        """So sánh luận giải về một sao từ các nguồn sách khác nhau."""
        from .knowledge_base import KnowledgeBase
        kb = KnowledgeBase()
        return kb.compare_sources(star_name)

    def list_knowledge(self) -> str:
        """Xem danh sách tất cả kiến thức trong kho tàng."""
        from .knowledge_base import KnowledgeBase
        kb = KnowledgeBase()
        return kb.list_entries()

    # ────────────── Final / Error ──────────────

    def final_answer(self, answer: str) -> str:
        """Kết luận cuối cùng của quá trình luận giải."""
        return answer

    def error_missing_tool(self, required_task: str) -> str:
        """Báo lỗi khi thiếu công cụ cho tác vụ."""
        return f"THIẾU CÔNG CỤ: {required_task}"
