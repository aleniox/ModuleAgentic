"""Knowledge Base for Tử Vi - Lưu trữ và truy xuất kiến thức từ sách & nguồn tham khảo"""
import json
import os
from typing import Optional


# ──────────────────────── KIẾN THỨC CƠ BẢN TỪ SÁCH ────────────────────────

# Tri thức từ Tử Vi Đẩu Số Toàn Thư và các sách kinh điển
CLASSICAL_KNOWLEDGE = {
    "general_rules": {
        "tu_vi_tinh_he": """
HỆ THỐNG TỬ VI ĐẨU SỐ:
- Tử Vi là môn thuật số dựa trên Thiên Văn - Lịch Pháp - Âm Dương Ngũ Hành.
- Hệ thống 14 chính tinh chia làm 2 nhóm: Tử Vi hệ (Tử Vi, Thiên Cơ, Thái Dương, Vũ Khúc, 
  Thiên Đồng, Liêm Trinh) và Thiên Phủ hệ (Thiên Phủ, Thái Âm, Tham Lang, Cự Môn, Thiên Tướng, 
  Thất Sát, Phá Quân, Thiên Lương).
- Mỗi chính tinh có vị trí miếu, vượng, đắc, hãm tại các cung khác nhau.
- Tứ Hóa (Hóa Lộc, Hóa Quyền, Hóa Khoa, Hóa Kỵ) xảy ra hàng năm dựa trên Can năm sinh.
""",
        "cuc_va_menh": """
NGŨ HÀNH CỤC VÀ MỆNH:
- Cục là nạp âm ngũ hành của Mệnh, quyết định tốc độ của đại hạn (số Cục × 12 = tuổi thọ tham khảo).
- Mệnh thuộc hành nào thì cần các sao có hành tương sinh, kỵ tương khắc.
- Cục quyết định số lượng sao trong đại hạn: Cục 2 (Thủy) = 24 tuổi/hạn, Cục 3 = 36 tuổi...
""",
        "am_duong_nam_nu": """
ÂM DƯƠNG - NAM NỮ:
- Dương nam (tuổi Dương + giới tính Nam): đại hạn thuận (đi xuôi chiều kim đồng hồ).
- Âm nữ (tuổi Âm + giới tính Nữ): đại hạn thuận.
- Âm nam (tuổi Âm + giới tính Nam): đại hạn nghịch (đi ngược chiều).
- Dương nữ (tuổi Dương + giới tính Nữ): đại hạn nghịch.
""",
        "cung_xung_chieu": """
CUNG XUNG CHIẾU - TAM HỢP - TỨ CHÍNH:
- Xung chiếu (đối cung): cung đối diện, ảnh hưởng qua lại mạnh mẽ.
  + Mệnh - Thiên Di (xuất ngoại), Phu Thê - Quan Lộc (hôn nhân & sự nghiệp), Tài - Phúc...
- Tam hợp: 3 cung cách nhau 4 cung tạo thành tam giác tương trợ.
  + Mệnh - Tài - Quan (tam hợp Mệnh - Tài - Quan là quan trọng nhất).
  + Phu - Tử - Di (tam hợp hôn nhân-con cái-xuất ngoại).
- Tứ chính: 4 cung tạo thành hình chữ thập, gồm Mệnh và tam hợp Mệnh.
""",
        "cach_cuc_dac_biet": """
CÁC CÁCH CỤC ĐẶC BIỆT:
1. TỬ PHỦ VŨ TƯỚNG (Tử Vi + Thiên Phủ + Vũ Khúc + Thiên Tướng):
   - Đại phú đại quý, làm quan to, giàu sang (nếu hội tụ tại Mệnh/Quan/Thân).
2. SÁT PHÁ LANG (Thất Sát + Phá Quân + Tham Lang):
   - Cách mạng, thăng trầm, thay đổi lớn, làm việc liều lĩnh, phi thường.
3. CƠ NGUYỆT ĐỒNG LƯƠNG (Thiên Cơ + Thái Âm + Thiên Đồng + Thiên Lương):
   - Hiền lương, thông minh, an nhàn, hợp làm công chức/nghề tự do.
4. CỰ MÔN - THIÊN CƠ:
   - Hùng biện, tư vấn, luật sư, ngoại giao.
5. TỬ VI - THAM LANG (Tử Tham):
   - Đào hoa, quyền quý, hưởng thụ, dễ sa ngã nếu không có chính tinh.
""",
    },

    "star_classification": {
        "14_chinh_tinh": {
            "Tử_Vi_hệ": ["Tử Vi", "Thiên Cơ", "Thái Dương", "Vũ Khúc", "Thiên Đồng", "Liêm Trinh"],
            "Thiên_Phủ_hệ": ["Thiên Phủ", "Thái Âm", "Tham Lang", "Cự Môn", "Thiên Tướng", "Thất Sát", "Phá Quân", "Thiên Lương"],
        },
        "cát_tinh": ["Tả Phụ", "Hữu Bật", "Văn Xương", "Văn Khúc", "Thiên Khôi", "Thiên Việt",
                      "Lộc Tồn", "Thiên Mã", "Hồng Loan", "Thiên Hỷ", "Giải Thần", "Tam Thai", "Bát Tọa",
                      "Thiên Quan", "Thiên Phúc", "Long Trì", "Phượng Các", "Ân Quang", "Thiên Quý"],
        "hung_tinh": {
            "sát_tinh": ["Kình Dương", "Đà La", "Hỏa Tinh", "Linh Tinh"],
            "không_kiếp": ["Địa Không", "Địa Kiếp"],
            "phụ_hung": ["Thiên Khốc", "Thiên Hư", "Phá Toái", "Âm Sát", "Kiếp Sát"],
            "tạp": ["Cô Thần", "Quả Tú", "Phi Liêm", "Hàm Trì", "Niên Giải"],
        },
    },

    "palace_system": {
        "12_cung_địa_bàn": [
            ("Mệnh", "Bản thân, tính cách, vận mệnh"),
            ("Huynh Đệ", "Anh chị em, bạn thân"),
            ("Phu Thê", "Hôn nhân, vợ chồng"),
            ("Tử Nữ", "Con cái, sinh nở"),
            ("Tài Bạch", "Tiền bạc, tài chính"),
            ("Tật Ách", "Sức khỏe, bệnh tật"),
            ("Thiên Di", "Xuất ngoại, di chuyển"),
            ("Giao Hữu", "Bạn bè, đồng nghiệp"),
            ("Quan Lộc", "Sự nghiệp, công danh"),
            ("Điền Trạch", "Nhà cửa, đất đai"),
            ("Phúc Đức", "Phúc phần, tổ tiên"),
            ("Phụ Mẫu", "Cha mẹ, dòng họ"),
        ],
        "tam_hop_cuc": [
            ("Mệnh - Tài Bạch - Quan Lộc", "Định phú quý, thế lực"),
            ("Phu Thê - Tật Ách - Tử Nữ", "Định hôn nhân con cái"),
            ("Huynh Đệ - Điền Trạch - Giao Hữu", "Định gia đình xã hội"),
            ("Phụ Mẫu - Phúc Đức - Thiên Di", "Định tiền vận xuất ngoại"),
        ],
    }
}


class KnowledgeBase:
    """Kho kiến thức Tử Vi từ sách vở và nguồn tham khảo.

    Cho phép lưu trữ, truy xuất, và mở rộng kiến thức về Tử Vi.
    """

    def __init__(self, kb_dir: Optional[str] = None):
        self._kb_dir = kb_dir or os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "knowledge"
        )
        self._user_entries: dict[str, str] = {}
        os.makedirs(self._kb_dir, exist_ok=True)
        self._load_user_entries()

    # ── Private ──

    def _user_db_path(self) -> str:
        return os.path.join(self._kb_dir, "user_knowledge.json")

    def _load_user_entries(self):
        path = self._user_db_path()
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as f:
                    self._user_entries = json.load(f)
            except (json.JSONDecodeError, IOError):
                self._user_entries = {}

    def _save_user_entries(self):
        path = self._user_db_path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._user_entries, f, ensure_ascii=False, indent=2)

    # ── Public API ──

    def query(self, topic: str) -> str:
        """Tra cứu kiến thức từ kho tàng (sách + người dùng).

        Tìm kiếm trên cả classical knowledge và user entries.

        Args:
            topic: Chủ đề cần tra cứu (vd: "Tử Phủ", "Tham Lang", "Tứ Hóa"...).

        Returns:
            Nội dung kiến thức tìm được.
        """
        results = []

        # 1. Classical knowledge
        for category, data in CLASSICAL_KNOWLEDGE.items():
            if isinstance(data, dict):
                for key, value in data.items():
                    if isinstance(value, str) and (topic.lower() in value.lower() or
                                                   topic.lower() in key.lower().replace("_", " ")):
                        results.append(f"[Kinh điển - {key}] {value.strip()}")
                    elif isinstance(value, dict):
                        # deep search
                        for k2, v2 in value.items():
                            k2_clean = k2.replace("_", " ")
                            if topic.lower() in k2_clean.lower():
                                if isinstance(v2, list):
                                    results.append(f"[Kinh điển - {k2_clean}]: {', '.join(str(x) for x in v2[:10])}")
                                elif isinstance(v2, dict):
                                    results.append(f"[Kinh điển - {k2_clean}]: {json.dumps(v2, ensure_ascii=False)[:500]}")
                                else:
                                    results.append(f"[Kinh điển - {k2_clean}]: {v2[:500] if isinstance(v2, str) else v2}")

        # 2. User entries
        for key, value in self._user_entries.items():
            if topic.lower() in key.lower() or topic.lower() in value.lower():
                results.append(f"[Người dùng - {key}]: {value[:500]}")

        if not results:
            return f"Không tìm thấy kiến thức về '{topic}' trong kho tàng."

        return "\n\n".join(results[:5])

    def add_knowledge(self, topic: str, content: str) -> str:
        """Thêm kiến thức mới vào kho tàng (từ người dùng hoặc sách).

        Args:
            topic: Chủ đề (vd: 'Ý nghĩa sao Thái Dương theo sách XYZ').
            content: Nội dung kiến thức.

        Returns:
            Thông báo kết quả.
        """
        self._user_entries[topic] = content
        self._save_user_entries()
        return f"✅ Đã thêm kiến thức '{topic}' vào kho tàng."

    def list_entries(self) -> str:
        """Xem danh sách các chủ đề đã lưu trong kho tàng."""
        classical_topics = []
        for category, data in CLASSICAL_KNOWLEDGE.items():
            if isinstance(data, dict):
                for key in data.keys():
                    classical_topics.append(f"  - [Cổ điển] {key.replace('_', ' ')}")
            elif isinstance(data, list):
                for item in data:
                    classical_topics.append(f"  - [Cổ điển] {item}")

        lines = ["📚 **KHO TÀNG KIẾN THỨC TỬ VI**", ""]
        lines.append("**Kiến thức cổ điển:**")
        lines.extend(classical_topics[:30])

        if self._user_entries:
            lines.append("")
            lines.append("**Kiến thức người dùng:**")
            for key in self._user_entries.keys():
                lines.append(f"  - {key}")

        return "\n".join(lines)

    def add_book_knowledge(self, book_name: str, star_name: str, content: str) -> str:
        """Thêm kiến thức từ sách về một sao cụ thể.

        Args:
            book_name: Tên sách/nguồn.
            star_name: Tên sao.
            content: Nội dung luận giải từ sách.

        Returns:
            Thông báo.
        """
        topic = f"[Sách: {book_name}] {star_name}"
        return self.add_knowledge(topic, content)

    def compare_sources(self, star_name: str) -> str:
        """So sánh luận giải về một sao từ các nguồn khác nhau.

        Args:
            star_name: Tên sao cần so sánh.

        Returns:
            So sánh các luận giải.
        """
        lines = [f"📖 **So sánh luận giải sao {star_name} từ các nguồn**", ""]

        # From classical knowledge
        classical = self.query(star_name)
        if classical:
            lines.append("**Kho tàng cổ điển:**")
            lines.append(classical[:1000])
            lines.append("")

        # From user entries
        user_found = False
        for key, value in self._user_entries.items():
            if star_name.lower() in key.lower():
                if not user_found:
                    lines.append("**Kiến thức người dùng:**")
                    user_found = True
                lines.append(f"_{key}_: {value[:500]}")
                lines.append("")

        if not user_found:
            lines.append("_(Không có kiến thức người dùng về sao này.)_")

        return "\n".join(lines)
