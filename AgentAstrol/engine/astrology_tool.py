"""Interpretation Engine for Tử Vi (Zi Wei Dou Shu) - Advanced Rule-based analysis

Phân tích chuyên sâu dựa trên:
1. Chính tinh & Phụ tinh đi kèm (Cát tinh, Sát tinh, Bại tinh)
2. Tam Phương Tứ Chính (Bản cung, Đối cung chính chiếu, 2 cung Tam hợp)
3. Giáp Cung (Giáp tả, giáp hữu - kẹp giữa các cát/sát tinh)
4. Nhị Hợp (Mối quan hệ nâng đỡ/kéo năng lượng)
5. Lục Hại (Cung gây xung đột/hại)
6. Các Cách Cục & Đặc tính riêng biệt
"""

import re
import json
from typing import Optional, Dict, Any, List

# ────────────────────────── STAR KNOWLEDGE BASE ──────────────────────────

STAR_MEANINGS = {
    # --- 14 Chính Tinh ---
    "Tử Vi": {
        "type": "major", "nature": "cát", "element": "Thổ",
        "meaning": "Vua của các sao, chủ về quyền quý, lãnh đạo, sang trọng. Ngự ở cung nào cung đó vững vàng.",
        "at_palace": {
            "Mệnh": "Người có uy quyền, tính trầm ổn, lãnh đạo bẩm sinh.",
            "Quan Lộc": "Công danh hiển hách, dễ làm lãnh đạo/quản lý.",
            "Tài Bạch": "Tiền bạc ổn định, giàu sang.",
            "Phu Thê": "Vợ/chồng có địa vị, vai vế trong xã hội.",
        },
        "combinations": {
            "Tử Phủ": "Tử Vi + Thiên Phủ: Quyền lực ổn định, phú quý song toàn.",
            "Tử Tướng": "Tử Vi + Thiên Tướng: Quyền uy, có tài tổ chức.",
            "Tử Sát": "Tử Vi + Thất Sát: Quyền lực kết hợp với uy mãnh, dễ thành công trong quân đội/pháp luật.",
            "Tử Phá": "Tử Vi + Phá Quân: Có tài phá mà không dựng được, dễ thăng trầm.",
            "Tử Tham": "Tử Vi + Tham Lang: Thích hưởng thụ, có uy quyền nhưng dễ sa ngã.",
            "Tử Vũ": "Tử Vi + Vũ Khúc: Tài chính vững, có năng lực kinh tế.",
            "Tử Phủ Vũ Tướng": "Bộ tứ Tử Phủ Vũ Tướng hội đủ: Đại phú đại quý, công hầu khanh tướng.",
        }
    },
    "Thiên Cơ": {
        "type": "major", "nature": "cát", "element": "Mộc",
        "meaning": "Sao về trí tuệ, tư duy, kế hoạch. Chủ về sự thông minh, biến động, hay thay đổi.",
        "at_palace": {
            "Mệnh": "Người thông minh, nhanh trí, thích nghiên cứu, hay suy nghĩ.",
            "Quan Lộc": "Hợp với nghề trí óc, khoa học, công nghệ.",
            "Thiên Di": "Hay đi xa, đi đây đi đó làm ăn.",
        },
        "combinations": {
            "Cơ Lương": "Thiên Cơ + Thiên Lương: Phúc tinh, thông minh, thích giúp người, hay đi đây đó.",
            "Cơ Cự": "Thiên Cơ + Cự Môn: Tranh luận, thông minh nhưng dễ khẩu thiệt.",
            "Cơ Nguyệt": "Thiên Cơ + Thái Âm: Mưu trí, nhạy cảm, hợp nghề văn/ngoại giao.",
        }
    },
    "Thái Dương": {
        "type": "major", "nature": "cát", "element": "Hỏa",
        "meaning": "Sao Mặt Trời, chủ về sự sáng sủa, công khai, nam tính, quý nhân.",
        "at_palace": {
            "Mệnh": "Người sáng sủa, hào phóng, nhiệt tình, thích giúp đỡ người khác.",
            "Quan Lộc": "Công danh sáng sủa, hợp chính trị, giáo dục.",
            "Tật Ách": "Ở cung Tật gốc miếu: mắt kém. Hãm: bệnh về tim/tim mạch.",
        },
        "combinations": {
            "Nhật Nguyệt": "Thái Dương + Thái Âm: Sáng suốt, công tư phân minh, vợ chồng hòa hợp.",
            "Nhật Lương": "Thái Dương + Thiên Lương: Phước lộc song toàn, làm việc thiện, tuổi già an nhàn.",
        }
    },
    "Vũ Khúc": {
        "type": "major", "nature": "cát", "element": "Kim",
        "meaning": "Sao về tài chính, võ nghiệp, kim tiền. Cứng rắn, nguyên tắc.",
        "at_palace": {
            "Mệnh": "Người cương trực, giỏi tài chính, làm việc nguyên tắc.",
            "Tài Bạch": "Tiền bạc tốt, giỏi đầu tư, kinh doanh.",
            "Quan Lộc": "Hợp ngành tài chính, ngân hàng, quân đội, luật pháp.",
        },
        "combinations": {
            "Vũ Sát": "Vũ Khúc + Thất Sát: Uy dũng, liều lĩnh, dễ giàu nhanh nhưng cũng dễ mất.",
            "Vũ Tham": "Vũ Khúc + Tham Lang: Tài năng nghệ thuật hoặc tài chính mạo hiểm, có quyền lực.",
            "Vũ Phủ": "Vũ Khúc + Thiên Phủ: Tài chính vững chắc, biết giữ của.",
        }
    },
    "Thiên Đồng": {
        "type": "major", "nature": "cát", "element": "Thủy",
        "meaning": "Sao phúc tinh, chủ về hòa hợp, trẻ trung, phúc đức.",
        "at_palace": {
            "Mệnh": "Người hiền hòa, trẻ lâu, dễ gần, được quý nhân phù trợ.",
            "Phúc Đức": "Phúc đức dồi dào, tuổi già an hưởng.",
            "Tử Nữ": "Con cái ngoan hiền, dễ nuôi.",
        },
        "combinations": {
            "Đồng Lương": "Thiên Đồng + Thiên Lương: Phúc tinh chiếu mệnh, cuộc đời bình an, có quý nhân giúp đỡ.",
            "Đồng Kỵ": "Thiên Đồng + Hóa Kỵ: Phúc giảm, phiền não nhiều hơn.",
        }
    },
    "Liêm Trinh": {
        "type": "major", "nature": "bán cát bán hung", "element": "Hỏa",
        "meaning": "Sao tượng trưng cho sự nghiêm khắc, hình phạt, tù ngục, nhưng cũng có thể là chức vụ lớn.",
        "at_palace": {
            "Mệnh": "Người cẩn thận, đa nghi, cương trực, làm kỷ luật hình pháp tốt.",
            "Quan Lộc": "Hợp ngành cảnh sát, quân đội, tòa án, kiểm toán.",
            "Tử Nữ": "Con muộn, hoặc cứng đầu, hay đau ốm.",
        },
        "combinations": {
            "Liêm Sát": "Liêm Trinh + Thất Sát: Hình hung, tù ngục nếu gặp thêm hung sát.",
            "Liêm Phá": "Liêm Trinh + Phá Quân: Thay đổi lớn trong cuộc đời, có những bước ngoặt.",
            "Liêm Tướng": "Liêm Trinh + Thiên Tướng: Quyền uy trong lĩnh vực kỷ luật.",
        }
    },
    "Thiên Phủ": {
        "type": "major", "nature": "cát", "element": "Thổ",
        "meaning": "Sao về sự ổn định, kho tàng, bảo thủ, an toàn.",
        "at_palace": {
            "Mệnh": "Người trầm ổn, bảo thủ, biết giữ gìn, sống nội tâm.",
            "Điền Trạch": "Nhà cửa bền vững, có nhiều bất động sản.",
            "Tài Bạch": "Tiền bạc ổn định, biết tiết kiệm, không phung phí.",
        },
        "combinations": {
            "Phủ Tướng": "Thiên Phủ + Thiên Tướng: Ổn định, có uy tín, hợp quản lý.",
            "Phủ Sát": "Thiên Phủ + Thất Sát: Trong ổn định có phá cách, liều lĩnh hơn.",
        }
    },
    "Thái Âm": {
        "type": "major", "nature": "cát", "element": "Thủy",
        "meaning": "Sao Mặt Trăng, chủ về sự dịu dàng, nữ tính, giàu cảm xúc, tài chính.",
        "at_palace": {
            "Mệnh": "Người dịu dàng, tế nhị, giàu tình cảm, có năng khiếu nghệ thuật.",
            "Tài Bạch": "Tiền bạc âm thầm, nhiều hơn bề ngoài.",
            "Điền Trạch": "Nhà cửa đẹp, có thể có nhiều nhà.",
        },
        "combinations": {
            "Nguyệt Lương": "Thái Âm + Thiên Lương: Phước đức vẹn toàn, an nhàn.",
            "Cơ Nguyệt": "Thiên Cơ + Thái Âm: Mưu trí, tài ngoại giao.",
        }
    },
    "Tham Lang": {
        "type": "major", "nature": "bán cát bán hung", "element": "Mộc",
        "meaning": "Sao về dục vọng, nghệ thuật, giải trí, ăn chơi. Khi hãm thì mưu mô, khi miếu thì tài hoa.",
        "at_palace": {
            "Mệnh": "Người đa tài, thích nghệ thuật, xã giao rộng, có năng khiếu.",
            "Tài Bạch": "Tiền bạc có từ giao tế, kinh doanh mạo hiểm.",
            "Phu Thê": "Dễ có nhiều mối quan hệ tình cảm.",
        },
        "combinations": {
            "Tham Vũ": "Tham Lang + Vũ Khúc: Tài năng đa diện, có thể giàu hoặc phá sản.",
            "Tham Sát": "Tham Lang + Thất Sát: Mưu lược, làm lớn, dám nghĩ dám làm.",
            "Tham Hỏa": "Tham Lang + Hỏa Tinh: Hỏa Tham cách: Phát nhanh dã như lôi, giàu có đột ngột.",
            "Tham Linh": "Tham Lang + Linh Tinh: Linh Tham cách: Bất ngờ phát tài, quyền uy.",
        }
    },
    "Cự Môn": {
        "type": "major", "nature": "bán cát bán hung", "element": "Thủy",
        "meaning": "Sao về miệng lưỡi, tranh luận, trí tuệ. Chủ về sự huyền bí, nghiên cứu.",
        "at_palace": {
            "Mệnh": "Người ăn nói giỏi, hợp nghề luật sư, MC, tư vấn. Nhưng dễ khẩu thiệt.",
            "Tài Bạch": "Tiền bạc từ giao tiếp, môi giới.",
            "Phu Thê": "Vợ/chồng hay nói, dễ có mâu thuẫn bằng lời.",
        },
        "combinations": {
            "Cự Cơ": "Cự Môn + Thiên Cơ: Hùng biện, thông minh, học rộng.",
            "Cự Nhật": "Cự Môn + Thái Dương: Miệng lưỡi sáng suốt, hợp làm chính trị.",
        }
    },
    "Thiên Tướng": {
        "type": "major", "nature": "cát", "element": "Thủy",
        "meaning": "Sao tướng tinh, chủ về uy nghi, lãnh đạo, phụ tá, tổ chức.",
        "at_palace": {
            "Mệnh": "Người uy nghi, có tài tổ chức, làm việc có nguyên tắc.",
            "Quan Lộc": "Hợp làm quản lý, tổ chức, điều hành.",
            "Phu Thê": "Vợ/chồng biết lo toan.",
        }
    },
    "Thất Sát": {
        "type": "major", "nature": "hung", "element": "Kim",
        "meaning": "Sao tướng quân, chủ về uy quyền, sát phạt, thay đổi, dũng mãnh.",
        "at_palace": {
            "Mệnh": "Người cương nghị, mạnh mẽ, quyết đoán, dám làm.",
            "Quan Lộc": "Hợp ngành võ, cảnh sát, thể thao, xây dựng.",
            "Tật Ách": "Cẩn thận về tai nạn, giải phẫu.",
        },
        "combinations": {
            "Sát Phá Lang": "Bộ sao cách mạng: Thất Sát + Phá Quân + Tham Lang. Cuộc đời thăng trầm, thay đổi lớn.",
        }
    },
    "Phá Quân": {
        "type": "major", "nature": "hung", "element": "Thủy",
        "meaning": "Sao phá hoại để xây dựng lại, chủ về thay đổi mạnh, phiêu lưu.",
        "at_palace": {
            "Mệnh": "Người ưa thay đổi, không chịu an phận, thích đi xa, mạo hiểm.",
            "Tài Bạch": "Tiền đến nhanh đi nhanh, phá rồi tạo lại.",
            "Phu Thê": "Hôn nhân dễ đổ vỡ hoặc khó khăn.",
        }
    },
    "Thiên Lương": {
        "type": "major", "nature": "cát", "element": "Mộc",
        "meaning": "Sao phúc, chủ về tuổi thọ, trí tuệ, phúc đức, thích giúp đời.",
        "at_palace": {
            "Mệnh": "Người nhân hậu, thích giúp người, sống chuẩn mực, có quý nhân.",
            "Phúc Đức": "Phúc đức lớn, sống thọ, con cháu hưởng.",
            "Tật Ách": "Ít bệnh nặng, nếu có bệnh cũng vượt qua dễ.",
            "Thiên Di": "Ra ngoài gặp quý nhân, hay đi xa.",
        },
        "combinations": {
            "Cơ Lương": "Thiên Cơ + Thiên Lương: Bộ sao phúc tinh, thông minh.",
            "Âm Lương": "Thái Âm + Thiên Lương: An nhàn, hưởng phúc.",
            "Dương Lương": "Thái Dương + Thiên Lương: Phúc đức, sáng suốt.",
            "Đồng Lương": "Thiên Đồng + Thiên Lương: Trọn đời bình an.",
        }
    },

    # --- Phụ Tinh / Cát Tinh / Sát Tinh / Ác Tinh ---
    "Tả Phụ": {"type": "minor_cat", "nature": "cát", "meaning": "Sao phụ tá, quý nhân, giúp đỡ, hợp tác thuận lợi."},
    "Hữu Bật": {"type": "minor_cat", "nature": "cát", "meaning": "Sao phụ trợ, có người nâng đỡ, bạn bè trợ lực."},
    "Văn Khúc": {"type": "minor_cat", "nature": "cát", "meaning": "Sao văn tinh, tài hoa, nghệ thuật, chứng chỉ, bằng cấp."},
    "Văn Xương": {"type": "minor_cat", "nature": "cát", "meaning": "Sao văn tinh, thông minh, học giỏi, thi cử đỗ đạt."},
    "Thiên Khôi": {"type": "minor_cat", "nature": "cát", "meaning": "Sao quý nhân đứng đầu, được cấp trên hoặc bậc trưởng bối giúp đỡ."},
    "Thiên Việt": {"type": "minor_cat", "nature": "cát", "meaning": "Sao quý nhân ngầm, được cấp dưới, bạn bè hoặc người âm giúp đỡ."},
    "Lộc Tồn": {"type": "minor_cat", "nature": "cát", "meaning": "Sao lộc trời ban, tiền bạc ổn định, giải trừ bớt hung nguy."},
    "Thiên Mã": {"type": "minor_cat", "nature": "cát", "meaning": "Sao năng động, bôn ba, bế tắc giải mở, có lợi khi đi xa."},
    "Hồng Loan": {"type": "minor_cat", "nature": "cát", "meaning": "Sao duyên dáng, tình duyên, vẻ đẹp, may mắn hôn nhân."},
    "Thiên Hỷ": {"type": "minor_cat", "nature": "cát", "meaning": "Sao hỷ tín, tin vui, hội họp, thêm người thêm của."},
    "Phong Cáo": {"type": "minor_cat", "nature": "cát", "meaning": "Bằng cấp, khen thưởng, danh dự."},
    "Đài Phụ": {"type": "minor_cat", "nature": "cát", "meaning": "Trợ lực, chức vị, sự nâng đỡ."},
    "Ân Quang": {"type": "minor_cat", "nature": "cát", "meaning": "Ơn trên phù hộ, cứu giải tai nạn, tấm lòng nhân hậu."},
    "Thiên Quý": {"type": "minor_cat", "nature": "cát", "meaning": "Quý nhân nâng đỡ, uy tín, danh dự."},

    "Kình Dương": {"type": "minor_sat", "nature": "hung", "meaning": "Sát tinh Kình Dương: chủ sự cọ sát, quyết liệt, va chạm, kiện tụng, phẫu thuật."},
    "Đà La": {"type": "minor_sat", "nature": "hung", "meaning": "Sát tinh Đà La: chủ sự trì trệ, kéo dài, dầm dề, nợ nần, ám muội."},
    "Hỏa Tinh": {"type": "minor_sat", "nature": "hung", "meaning": "Hỏa sát tinh: chủ sự nóng nảy, bộc phát nhanh, tai nạn hỏa hoạn, mất bế tắc."},
    "Linh Tinh": {"type": "minor_sat", "nature": "hung", "meaning": "Linh sát tinh âm thầm: chủ sự lo âu, phiền muộn kéo dài, thần kinh căng thẳng."},
    "Địa Không": {"type": "minor_sat", "nature": "hung", "meaning": "Không sát tinh: chủ sự hư không, thất bại bất ngờ, phá vỡ kế hoạch, tư duy độc lạ."},
    "Địa Kiếp": {"type": "minor_sat", "nature": "hung", "meaning": "Kiếp sát tinh: chủ sự cướp đoạt, tai ương đột ngột, tổn thất tiền của nặng nề."},

    "Thiên Khốc": {"type": "minor_bai", "nature": "hung", "meaning": "Sao buồn phiền, nước mắt, sầu muộn."},
    "Thiên Hư": {"type": "minor_bai", "nature": "hung", "meaning": "Sao hư danh, lãng phí, thất vọng."},
    "Thiên Hình": {"type": "minor_bai", "nature": "hung", "meaning": "Sao hình phạt, kỷ luật, mổ xẻ, pháp luật nghiêm khắc."},
    "Thiên Diêu": {"type": "minor_bai", "nature": "hung", "meaning": "Sao tình cảm ảo tưởng, mê muội, dị đoan."},
    "Tang Môn": {"type": "minor_bai", "nature": "hung", "meaning": "Sao lo lắng, bệnh tật gia đình, ưu sầu."},
    "Bạch Hổ": {"type": "minor_bai", "nature": "hung", "meaning": "Sao ngạo mạn, tai nạn huyết quang, tranh chấp."},
    "Cô Thần": {"type": "minor_bai", "nature": "hung", "meaning": "Sao cô đơn, ít chia sẻ, tự lập."},
    "Quả Tú": {"type": "minor_bai", "nature": "hung", "meaning": "Sao cô độc, giữ kẽ, khó gần."},

    # --- Vòng Tràng Sinh 12 sao ---
    "Tràng Sinh": {"type": "changsheng", "nature": "cát", "meaning": "Tràng Sinh: Khởi đầu tốt đẹp, sinh khí dồi dào, sinh cơ phát triển."},
    "Mộc Dục": {"type": "changsheng", "nature": "cát", "meaning": "Mộc Dục: Tắm rửa, tươi mới, đào hoa nhưng dễ lúng túng."},
    "Quan Đới": {"type": "changsheng", "nature": "cát", "meaning": "Quan Đới: Đeo đai quan, trưởng thành, có danh vị, thăng tiến."},
    "Lâm Quan": {"type": "changsheng", "nature": "cát", "meaning": "Lâm Quan: Vào đời, tự lập, năng lực quản lý tốt, làm quan."},
    "Đế Vượng": {"type": "changsheng", "nature": "cát", "meaning": "Đế Vượng: Cực thịnh, quyền lực đỉnh cao, năng lượng dồi dào nhất."},
    "Suy": {"type": "changsheng", "nature": "hung", "meaning": "Suy: Qua thời cực thịnh, yếu dần, tính tĩnh lặng, cẩn trọng."},
    "Bệnh": {"type": "changsheng", "nature": "hung", "meaning": "Bệnh: Mệt mỏi, suy nhược, ít hăng hái."},
    "Tử": {"type": "changsheng", "nature": "hung", "meaning": "Tử: Trầm lặng, khép lại, bất động, ít biến động."},
    "Mộ": {"type": "changsheng", "nature": "bán cát bán hung", "meaning": "Mộ: Tích trữ, cất giữ, tiềm ẩn, kho tàng."},
    "Tuyệt": {"type": "changsheng", "nature": "hung", "meaning": "Tuyệt: Chấm dứt hoàn toàn, xáo trộn, tái thiết từ đầu."},
    "Thai": {"type": "changsheng", "nature": "cát", "meaning": "Thai: Mầm sống mới bắt đầu hình thành, ấp ủ ý tưởng."},
    "Dưỡng": {"type": "changsheng", "nature": "cát", "meaning": "Dưỡng: Nuôi dưỡng, chăm sóc, chuẩn bị tái sinh."},

    # --- Vòng Thái Tuế 12 sao ---
    "Thái Tuế": {"type": "thaituie", "nature": "cát", "meaning": "Thái Tuế: Chính vị, danh chính ngôn thuận, lập trường kiên định, có tiếng nói uy danh."},
    "Thiếu Dương": {"type": "thaituie", "nature": "cát", "meaning": "Thiếu Dương: Thông minh, sắc sảo, hăng hái nhưng dễ bị lấn lướt, cần nhẫn nại."},
    "Tang Môn": {"type": "thaituie", "nature": "hung", "meaning": "Tang Môn: Lo âu, buồn phiền, nhiều trăn trở, gia đạo sầu muộn."},
    "Thiếu Âm": {"type": "thaituie", "nature": "cát", "meaning": "Thiếu Âm: Nhẫn nại, dịu dàng, kín kẽ nhưng hay chịu thiệt thòi ngầm."},
    "Quan Phù": {"type": "thaituie", "nature": "bán cát bán hung", "meaning": "Quan Phù: Nguyên tắc, chứng từ, giấy tờ pháp lý, tranh luận chính kiến."},
    "Tử Phù": {"type": "thaituie", "nature": "hung", "meaning": "Tử Phù: Tổn thất nhỏ, cẩn trọng tiêu hao, giữ gìn tài sản."},
    "Tuế Phá": {"type": "thaituie", "nature": "hung", "meaning": "Tuế Phá: Bứt phá, chống đối, không chịu an phận, thay đổi tiêu tốn."},
    "Long Đức": {"type": "thaituie", "nature": "cát", "meaning": "Long Đức: Đức độ, quý nhân, nhân hậu, cứu giải tai họa."},
    "Bạch Hổ": {"type": "thaituie", "nature": "hung", "meaning": "Bạch Hổ: Quyết liệt, uy nghi, ngạo mạn, cẩn thận va chạm huyết quang."},
    "Phúc Đức": {"type": "thaituie", "nature": "cát", "meaning": "Phúc Đức: Phúc khí trời ban, ơn trên gìn giữ, nhân hậu."},
    "Điếu Khách": {"type": "thaituie", "nature": "bán cát bán hung", "meaning": "Điếu Khách: Xã giao, hiếu động, mạo hiểm, ham vui, nghệ sĩ."},
    "Trực Phù": {"type": "thaituie", "nature": "bán cát bán hung", "meaning": "Trực Phù: Nhẫn nại, vất vả, thừa hành, chịu thiệt thòi trước rồi bù đắp sau."},

    "Hóa Lộc": {"type": "hua", "nature": "cát", "meaning": "Hóa Lộc: Tài lộc dồi dào, thuận lợi, tăng may mắn cho bản tinh."},
    "Hóa Quyền": {"type": "hua", "nature": "cát", "meaning": "Hóa Quyền: Quyền lực, uy thế, khả năng chi phối và làm chủ."},
    "Hóa Khoa": {"type": "hua", "nature": "cát", "meaning": "Hóa Khoa: Danh tiếng, bằng cấp, tri thức, đệ nhất giải thần."},
    "Hóa Kỵ": {"type": "hua", "nature": "hung", "meaning": "Hóa Kỵ: Trở ngại, khẩu thiệt, nghi ngờ, nợ nần, thị phi."},
}

PALACE_MEANINGS = {
    "Mệnh": {"meaning": "Bản thân, khí chất, tính cách, vận mệnh tổng thể."},
    "Huynh Đệ": {"meaning": "Anh chị em, bạn bè thân thiết, trợ lực gia đình."},
    "Phu Thê": {"meaning": "Hôn nhân, người bạn đời, quan hệ tình cảm."},
    "Tử Nữ": {"meaning": "Con cái, sự sinh nở, nuôi dạy con."},
    "Tài Bạch": {"meaning": "Tiền bạc, tài chính, năng lực kiếm tiền."},
    "Tật Ách": {"meaning": "Sức khỏe, bệnh tật, tai họa, sự an nguy."},
    "Thiên Di": {"meaning": "Xuất ngoại, quan hệ đối ngoại, bôi trôi khi ra ngoài."},
    "Giao Hữu": {"meaning": "Bạn bè, đồng nghiệp, cấp dưới, mạng lưới xã hội."},
    "Quan Lộc": {"meaning": "Công danh, sự nghiệp, chức vụ, môi trường làm việc."},
    "Điền Trạch": {"meaning": "Nhà cửa, đất đai, bất động sản, gia sản."},
    "Phúc Đức": {"meaning": "Phúc phần, tâm linh, dòng họ, đời sống tinh thần."},
    "Phụ Mẫu": {"meaning": "Cha mẹ, bậc tiền bối, nền tảng gia đình."},
}

# ────────────────────────── RELATIONAL CALCULATIONS ──────────────────────────

def _find_palace(chart_data: dict, palace_name: str) -> Optional[dict]:
    """Tìm cung theo tên."""
    for p in chart_data.get("palaces", []):
        if p["name"].lower() == palace_name.lower().strip():
            return p
    return None


def _get_palace_by_index(chart_data: dict, idx: int) -> Optional[dict]:
    """Tìm cung theo chỉ số index (0-11)."""
    norm_idx = idx % 12
    for p in chart_data.get("palaces", []):
        if p.get("index") == norm_idx:
            return p
    return None


def _get_star_names_raw(palace: dict) -> List[str]:
    """Lấy danh sách tất cả các sao trong cung."""
    names = []
    for category in ["major_stars", "other_major_stars", "minor_stars"]:
        for s in palace.get(category, []):
            n = s.get("name", "")
            if n:
                names.append(n)
    return names


def _strip_star_name(star_name: str) -> str:
    """Loại bỏ hậu tố [Hóa Lộc], [Hóa Kỵ]... để lấy tên sao gốc."""
    return star_name.split(" [")[0] if "[" in star_name else star_name


def _get_all_stars_info(palace: dict) -> dict:
    """Phân loại sao trong cung thành Chính tinh, Cát tinh, Sát tinh, Bại tinh, Tứ Hóa."""
    result = {
        "major": [],
        "minor_cat": [],
        "minor_sat": [],
        "minor_bai": [],
        "hua": [],
        "raw_names": []
    }
    for category in ["major_stars", "other_major_stars", "minor_stars"]:
        for s in palace.get(category, []):
            raw = s.get("name", "")
            clean = _strip_star_name(raw)
            brightness = s.get("brightness", "")
            star_info = {"name": clean, "raw": raw, "brightness": brightness}

            result["raw_names"].append(clean)
            if "[" in raw:
                hua_type = raw.split("[")[1].rstrip("]")
                result["hua"].append(f"{clean} [{hua_type}]")

            sm = STAR_MEANINGS.get(clean, {})
            stype = sm.get("type", "")

            if stype == "major" or category == "major_stars":
                result["major"].append(star_info)
            elif stype == "minor_cat":
                result["minor_cat"].append(star_info)
            elif stype == "minor_sat":
                result["minor_sat"].append(star_info)
            elif stype == "minor_bai":
                result["minor_bai"].append(star_info)
            elif stype == "hua":
                result["hua"].append(raw)
            else:
                # Default fallback based on nature
                if sm.get("nature") == "cát":
                    result["minor_cat"].append(star_info)
                elif sm.get("nature") == "hung":
                    result["minor_sat"].append(star_info)

    return result


# ────────────────────────── CORE ANALYZERS ──────────────────────────

def analyze_tam_phuong_tu_chinh(chart_data: dict, palace_name: str = "Mệnh") -> str:
    """Phân tích Tam Phương Tứ Chính cho một cung.

    Gồm 4 cung:
    - Bản cung (Tọa thủ)
    - Đối cung (Chính chiếu: index + 6)
    - Tam hợp 1 (index + 4)
    - Tam hợp 2 (index + 8)
    """
    target = _find_palace(chart_data, palace_name)
    if not target:
        return f"Không tìm thấy cung '{palace_name}'."

    idx = target["index"]
    doi_cung = _get_palace_by_index(chart_data, (idx + 6) % 12)
    tam_hop1 = _get_palace_by_index(chart_data, (idx + 4) % 12)
    tam_hop2 = _get_palace_by_index(chart_data, (idx + 8) % 12)

    lines = [f"📐 **Tam Phương Tứ Chính của Cung {palace_name}**"]

    palace_group = [
        ("Tọa thủ (Bản cung)", target),
        ("Chính chiếu (Đối cung)", doi_cung),
        ("Tam hợp 1", tam_hop1),
        ("Tam hợp 2", tam_hop2),
    ]

    all_chinh_tinh = []
    all_cat_tinh = []
    all_sat_tinh = []
    all_tu_hoa = []

    for role, p in palace_group:
        if not p:
            continue
        p_name = p["name"]
        info = _get_all_stars_info(p)

        maj_str = ", ".join(f"{s['name']}({s['brightness']})" if s['brightness'] else s['name'] for s in info["major"]) or "Vô chính diệu"
        cat_str = ", ".join(s['name'] for s in info["minor_cat"]) or "Không"
        sat_str = ", ".join(s['name'] for s in info["minor_sat"]) or "Không"
        hua_str = ", ".join(info["hua"]) or "Không"

        lines.append(f"  - **{role} [{p_name}]**:")
        lines.append(f"    + Chính tinh: {maj_str}")
        lines.append(f"    + Cát tinh: {cat_str}")
        lines.append(f"    + Sát tinh: {sat_str}")
        if info["hua"]:
            lines.append(f"    + Tứ Hóa: {hua_str}")

        all_chinh_tinh.extend([s['name'] for s in info["major"]])
        all_cat_tinh.extend([s['name'] for s in info["minor_cat"]])
        all_sat_tinh.extend([s['name'] for s in info["minor_sat"]])
        all_tu_hoa.extend(info["hua"])

    # Đánh giá tổng hợp Tam Phương Tứ Chính
    lines.append("\n**Tổng hợp hội chiếu Tam Phương Tứ Chính:**")
    lines.append(f"  - Tổng số Cát tinh chiếu: {len(all_cat_tinh)} ({', '.join(set(all_cat_tinh)) if all_cat_tinh else 'None'})")
    lines.append(f"  - Tổng số Sát tinh chiếu: {len(all_sat_tinh)} ({', '.join(set(all_sat_tinh)) if all_sat_tinh else 'None'})")

    if len(all_cat_tinh) > len(all_sat_tinh):
        lines.append("  → Tam phương hội tụ nhiều Cát tinh: Thế lá số vững vàng, dễ gặp quý nhân nâng đỡ.")
    elif len(all_sat_tinh) > len(all_cat_tinh):
        lines.append("  → Tam phương hội tụ nhiều Sát tinh: Xung chiếu nhiều áp lực, cần nghị lực và cẩn trọng.")
    else:
        lines.append("  → Cát Sát tinh quân bình: Cuộc đời có cơ hội nhưng đi kèm thử thách.")

    return "\n".join(lines)


def analyze_giap_cung_nhi_hop_luc_hai(chart_data: dict, palace_name: str = "Mệnh") -> str:
    """Phân tích quan hệ Giáp Cung, Nhị Hợp và Lục Hại.

    - Giáp Cung: 2 cung kẹp bên trái (idx-1) và bên phải (idx+1)
    - Nhị Hợp: Cung nhị hợp theo địa chi
    - Lục Hại: Cung lục hại xung đột
    """
    target = _find_palace(chart_data, palace_name)
    if not target:
        return f"Không tìm thấy cung '{palace_name}'."

    idx = target["index"]

    # Giáp cung
    giap_trai = _get_palace_by_index(chart_data, (idx - 1) % 12)
    giap_phai = _get_palace_by_index(chart_data, (idx + 1) % 12)

    # Nhị hợp
    nhi_hop_idx = (1 - idx) % 12 if idx in (0, 1) else (13 - idx) % 12
    nhi_hop_palace = _get_palace_by_index(chart_data, nhi_hop_idx)

    # Lục hại
    luc_hai_idx = (7 - idx) % 12
    luc_hai_palace = _get_palace_by_index(chart_data, luc_hai_idx)

    lines = [f"🔗 **Quan Hệ Giáp Cung - Nhị Hợp - Lục Hại của Cung {palace_name}**"]

    # 1. Giáp Cung
    trai_stars = _get_star_names_raw(giap_trai) if giap_trai else []
    phai_stars = _get_star_names_raw(giap_phai) if giap_phai else []
    flank_stars = set(trai_stars + phai_stars)

    lines.append(f"  - **Giáp Cung (Kẹp hai bên: {giap_trai['name'] if giap_trai else '?'} & {giap_phai['name'] if giap_phai else '?'})**:")
    
    # Kiểm tra các cách cục Giáp nổi tiếng
    giap_features = []
    if "Kình Dương" in flank_stars and "Đà La" in flank_stars:
        giap_features.append("⚠️ **Giáp Kình Đà**: Mệnh/Thân nằm giữa Kình Dương và Đà La (thường có Lộc Tồn tọa thủ). Cẩn thận áp lực, rủi ro cọ sát.")
    if "Địa Không" in flank_stars and "Địa Kiếp" in flank_stars:
        giap_features.append("⚠️ **Giáp Không Kiếp**: Nằm giữa Địa Không và Địa Kiếp. Chịu nhiều biến động, lo âu bất ngờ.")
    if "Hỏa Tinh" in flank_stars and "Linh Tinh" in flank_stars:
        giap_features.append("⚠️ **Giáp Hỏa Linh**: Nằm giữa Hỏa Tinh và Linh Tinh. Dễ tính tình nóng nảy, gặp tai bộc phát.")
    if "Văn Xương" in flank_stars and "Văn Khúc" in flank_stars:
        giap_features.append("✨ **Giáp Xương Khúc**: Nằm giữa Văn Xương và Văn Khúc. Quý khí văn chương, thông minh, lịch thiệp.")
    if "Thiên Khôi" in flank_stars and "Thiên Việt" in flank_stars:
        giap_features.append("✨ **Giáp Khôi Việt**: Nằm giữa Thiên Khôi và Thiên Việt. Được quý nhân nâng đỡ hai đầu.")
    if "Tả Phụ" in flank_stars and "Hữu Bật" in flank_stars:
        giap_features.append("✨ **Giáp Tả Hữu**: Nằm giữa Tả Phụ và Hữu Bật. Được nhiều người trợ lực, bạn bè giúp đỡ.")

    if giap_features:
        for gf in giap_features:
            lines.append(f"    {gf}")
    else:
        lines.append("    + Không phát hiện bộ Giáp Cung đặc biệt nổi bật.")

    # 2. Nhị Hợp
    if nhi_hop_palace:
        nh_info = _get_all_stars_info(nhi_hop_palace)
        lines.append(f"\n  - **Nhị Hợp (Cung {nhi_hop_palace['name']})**:")
        lines.append(f"    + Chính tinh: {', '.join(s['name'] for s in nh_info['major']) or 'Vô chính diệu'}")
        lines.append(f"    + Cát tinh nâng đỡ: {', '.join(s['name'] for s in nh_info['minor_cat']) or 'Không'}")
        lines.append(f"    + Sát tinh ảnh hưởng: {', '.join(s['name'] for s in nh_info['minor_sat']) or 'Không'}")
        lines.append(f"    → Ý nghĩa: Cung {nhi_hop_palace['name']} nhị hợp ngầm hỗ trợ/tương tác với cung {palace_name}.")

    # 3. Lục Hại
    if luc_hai_palace:
        lh_info = _get_all_stars_info(luc_hai_palace)
        lines.append(f"\n  - **Lục Hại (Cung {luc_hai_palace['name']})**:")
        lines.append(f"    + Chính tinh: {', '.join(s['name'] for s in lh_info['major']) or 'Vô chính diệu'}")
        lines.append(f"    + Sát/Ác tinh gây hại: {', '.join(s['name'] for s in lh_info['minor_sat'] + lh_info['minor_bai']) or 'Không'}")
        lines.append(f"    → Ý nghĩa: Cung {luc_hai_palace['name']} xung hại, cần lưu ý các mâu thuẫn ẩn chìm.")

    return "\n".join(lines)


# ────────────────────────── MAIN ANALYSIS FUNCTIONS ──────────────────────────

def analyze_palace_detail(chart_data: dict, palace_name: str = "Mệnh") -> str:
    """Phân tích chi tiết một cung cụ thể trên lá số (bao gồm Tam Phương Tứ Chính & Giáp Cung)."""
    palace = _find_palace(chart_data, palace_name)
    if not palace:
        return f"Không tìm thấy cung '{palace_name}'."

    info = PALACE_MEANINGS.get(palace_name, {"meaning": "Cung chức năng lá số"})
    stars_info = _get_all_stars_info(palace)

    lines = [f"📋 **PHÂN TÍCH CHI TIẾT CUNG {palace_name.upper()}**"]
    lines.append(f"_Chức năng: {info['meaning']}_")

    # 1. Tọa thủ (Bản cung)
    lines.append("\n**1. Tọa Thủ (Bản Cung):**")
    cs_star = palace.get("changsheng_star", "")
    if cs_star:
        sm_cs = STAR_MEANINGS.get(cs_star, {})
        lines.append(f"  - **Vòng Tràng Sinh:** {cs_star} ({sm_cs.get('meaning', '')})")
    tt_star = palace.get("thai_tue_star", "")
    if tt_star:
        sm_tt = STAR_MEANINGS.get(tt_star, {})
        lines.append(f"  - **Vòng Thái Tuế:** {tt_star} ({sm_tt.get('meaning', '')})")

    if stars_info["major"]:
        lines.append("  - **Chính tinh:** " + ", ".join(f"{s['name']} ({s['brightness']})" if s['brightness'] else s['name'] for s in stars_info["major"]))
        for s in stars_info["major"]:
            sn = s["name"]
            if sn in STAR_MEANINGS:
                sm = STAR_MEANINGS[sn]
                meaning = sm.get("at_palace", {}).get(palace_name, sm["meaning"])
                lines.append(f"    + **{sn}** (hành {sm.get('element', '?')}): {meaning}")
    else:
        lines.append("  - **Vô Chính Diệu** (Không có chính tinh tọa thủ). Mượn chính tinh từ cung đối chiếu để luận.")

    if stars_info["minor_cat"]:
        lines.append("  - **Cát tinh đi kèm:** " + ", ".join(s["name"] for s in stars_info["minor_cat"]))
        for s in stars_info["minor_cat"]:
            sn = s["name"]
            if sn in STAR_MEANINGS:
                lines.append(f"    + **{sn}**: {STAR_MEANINGS[sn]['meaning']}")

    if stars_info["minor_sat"]:
        lines.append("  - **Sát tinh đi kèm:** " + ", ".join(s["name"] for s in stars_info["minor_sat"]))
        for s in stars_info["minor_sat"]:
            sn = s["name"]
            if sn in STAR_MEANINGS:
                lines.append(f"    + ⚠️ **{sn}**: {STAR_MEANINGS[sn]['meaning']}")

    if stars_info["minor_bai"]:
        lines.append("  - **Bại tinh / Ác tinh đi kèm:** " + ", ".join(s["name"] for s in stars_info["minor_bai"]))

    if stars_info["hua"]:
        lines.append("  - **Tứ Hóa tại cung:** " + ", ".join(stars_info["hua"]))

    # 2. Tam Phương Tứ Chính
    lines.append("\n" + analyze_tam_phuong_tu_chinh(chart_data, palace_name))

    # 3. Giáp Cung & Nhị Hợp & Lục Hại
    lines.append("\n" + analyze_giap_cung_nhi_hop_luc_hai(chart_data, palace_name))

    return "\n".join(lines)


def analyze_star_combinations(chart_data: dict) -> str:
    """Phân tích các bộ sao đặc biệt, miếu hãm và Tứ Hóa."""
    lines = ["📋 **PHÂN TÍCH CÁC BỘ SAO ĐẶC BIỆT & TỨ HÓA**"]

    all_major = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = _strip_star_name(s["name"])
            all_major[name] = p["name"]

    major_names = set(all_major.keys())

    famous_combos = {
        "Tử Phủ Vũ Tướng": ({"Tử Vi", "Thiên Phủ", "Vũ Khúc", "Thiên Tướng"}, "Bộ tứ quyền lực: Đại phú đại quý, công danh hiển hách, lãnh đạo."),
        "Sát Phá Lang": ({"Thất Sát", "Phá Quân", "Tham Lang"}, "Bộ ba cách mạng: Cuộc đời thăng trầm, tính cách mạnh mẽ, dám bứt phá."),
        "Cơ Nguyệt Đồng Lương": ({"Thiên Cơ", "Thái Âm", "Thiên Đồng", "Thiên Lương"}, "Bộ bốn hiền lương: Thông minh, an nhàn, thích hợp công chức, nghiên cứu."),
        "Cự Nhật": ({"Cự Môn", "Thái Dương"}, "Bộ Cự Nhật: Hùng biện, ngoại giao, chính trị, danh tiếng."),
        "Tham Hỏa / Tham Linh": ({"Tham Lang"}, "Hỏa Tham / Linh Tham cách: Phát tài đột ngột, thăng tiến nhanh chóng."),
    }

    found = []
    for combo_name, (stars_needed, desc) in famous_combos.items():
        if stars_needed.issubset(major_names):
            locs = ", ".join(f"{s}(cung {all_major.get(s, '?')})" for s in stars_needed)
            found.append(f"  - ✨ **{combo_name}**: {locs}\n    → _Ý nghĩa: {desc}_")

    if found:
        lines.append("\n**Các Cách Cục Nổi Bật:**")
        lines.extend(found)
    else:
        lines.append("\n_Không phát hiện cách cục lớn nổi bật._")

    # Phân tích Tứ Hóa
    hua_map = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []) + p.get("minor_stars", []):
            raw = s.get("name", "")
            if "[" in raw:
                star_clean = _strip_star_name(raw)
                hua_type = raw.split("[")[1].rstrip("]")
                hua_map[hua_type] = {"star": star_clean, "palace": p["name"]}

    lines.append("\n**Phân Tích Tứ Hóa (Lộc, Quyền, Khoa, Kỵ):**")
    for ht in ["Hóa Lộc", "Hóa Quyền", "Hóa Khoa", "Hóa Kỵ"]:
        if ht in hua_map:
            item = hua_map[ht]
            sm = STAR_MEANINGS.get(ht, {})
            lines.append(f"  - **{ht}** tại sao **{item['star']}** (cung **{item['palace']}**): {sm.get('meaning', '')}")
        else:
            lines.append(f"  - **{ht}**: Không có trên lá số")

    return "\n".join(lines)


def analyze_star_strength(chart_data: dict) -> str:
    """Phân tích cường độ sao (Miếu, Vượng, Đắc, Hãm)."""
    lines = ["📋 **PHÂN TÍCH CƯỜNG ĐỘ SAO (MIẾU - VƯỢNG - ĐẮC - HÃM)**"]

    bright_map = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = _strip_star_name(s["name"])
            bright = s.get("brightness", "Bình")
            bright_map[name] = {"palace": p["name"], "brightness": bright}

    for star, info in bright_map.items():
        b = info["brightness"]
        status = "✨ Miếu/Vượng/Đắc (Tốt)" if b in ("miếu", "vượng", "đắc") else "⚠️ Hãm địa (Xấu/Giảm tốt)"
        lines.append(f"  - **{star}** (cung {info['palace']}): _{b}_ → {status}")

    return "\n".join(lines)


def analyze_five_elements(chart_data: dict) -> str:
    """Phân tích Ngũ hành - Cục và Mệnh."""
    lines = ["📋 **PHÂN TÍCH NGŨ HÀNH CỤC & MỆNH**"]
    cuc = chart_data.get("five_elements_class", "")
    four_pillars = chart_data.get("four_pillars", "")

    lines.append(f"  - **Tứ Trụ:** {four_pillars}")
    lines.append(f"  - **Ngũ Hành Cục:** {cuc}")
    return "\n".join(lines)


def analyze_period(chart_data: dict, age: int = 30) -> str:
    """Phân tích đại hạn (vận hạn 10 năm)."""
    lines = [f"📋 **PHÂN TÍCH VẬN HẠN (TUỔI {age})**"]
    cuc = chart_data.get("five_elements_class", "")
    lines.append(f"  - **Ngũ Hành Cục:** {cuc}")
    lines.append(f"  - **Tuổi hiện tại:** {age}")
    return "\n".join(lines)


def analyze_self(chart_data: dict) -> str:
    """Tổng hợp toàn bộ lá số."""
    return analyze_palace_detail(chart_data, "Mệnh")


def analyze_search_terms(chart_data: dict) -> str:
    """Tạo từ khóa tìm kiếm internet."""
    terms = ["Tử Vi Đẩu Số", "Cách cục tử vi"]
    return json.dumps({"search_terms": terms}, ensure_ascii=False, indent=2)


def analyze_extra_palace(chart_data: dict, palace_name: str) -> str:
    """Phân tích cung phụ bổ sung."""
    return analyze_palace_detail(chart_data, palace_name)


# ────────────────────────── PHI HÓA TỨ HÓA (FLYING TRANSFORMATIONS) ──────────────────────────

CAN_TU_HOA = {
    "Giáp": {"Hóa Lộc": "Liêm Trinh", "Hóa Quyền": "Phá Quân", "Hóa Khoa": "Vũ Khúc", "Hóa Kỵ": "Thái Dương"},
    "Ất": {"Hóa Lộc": "Thiên Cơ", "Hóa Quyền": "Thiên Lương", "Hóa Khoa": "Tử Vi", "Hóa Kỵ": "Thái Âm"},
    "Bính": {"Hóa Lộc": "Thiên Đồng", "Hóa Quyền": "Thiên Cơ", "Hóa Khoa": "Văn Xương", "Hóa Kỵ": "Liêm Trinh"},
    "Đinh": {"Hóa Lộc": "Thái Âm", "Hóa Quyền": "Thiên Đồng", "Hóa Khoa": "Thiên Cơ", "Hóa Kỵ": "Cự Môn"},
    "Mậu": {"Hóa Lộc": "Tham Lang", "Hóa Quyền": "Thái Âm", "Hóa Khoa": "Hữu Bật", "Hóa Kỵ": "Thiên Cơ"},
    "Kỷ": {"Hóa Lộc": "Vũ Khúc", "Hóa Quyền": "Tham Lang", "Hóa Khoa": "Thiên Lương", "Hóa Kỵ": "Văn Khúc"},
    "Canh": {"Hóa Lộc": "Thái Dương", "Hóa Quyền": "Vũ Khúc", "Hóa Khoa": "Thái Âm", "Hóa Kỵ": "Thiên Đồng"},
    "Tân": {"Hóa Lộc": "Cự Môn", "Hóa Quyền": "Thái Dương", "Hóa Khoa": "Văn Khúc", "Hóa Kỵ": "Văn Xương"},
    "Nhâm": {"Hóa Lộc": "Thiên Lương", "Hóa Quyền": "Tử Vi", "Hóa Khoa": "Tả Phụ", "Hóa Kỵ": "Vũ Khúc"},
    "Quý": {"Hóa Lộc": "Phá Quân", "Hóa Quyền": "Cự Môn", "Hóa Khoa": "Thái Âm", "Hóa Kỵ": "Tham Lang"},
}


def _build_star_location_map(chart_data: dict) -> dict:
    """Tạo bản đồ tra cứu vị trí cung chứa từng sao."""
    star_map = {}
    for p in chart_data.get("palaces", []):
        pname = p["name"]
        for cat in ["major_stars", "other_major_stars", "minor_stars"]:
            for s in p.get(cat, []):
                clean = _strip_star_name(s.get("name", ""))
                if clean:
                    star_map[clean] = pname
    return star_map


def analyze_phi_hoa(chart_data: dict, palace_name: str = "Mệnh") -> str:
    """Phân tích Phi Hóa Tứ Hóa từ một cung (ví dụ Mệnh, Quan Lộc, Tài Bạch...).

    Xác định Can cung và đường bay của Hóa Lộc, Hóa Quyền, Hóa Khoa, Hóa Kỵ
    tới các cung mục tiêu, đánh giá Tự Hóa và Xung chiếu.
    """
    target_palace = _find_palace(chart_data, palace_name)
    if not target_palace:
        return f"Không tìm thấy cung '{palace_name}'."

    stem = target_palace.get("heavenly_stem", "")
    if not stem or stem not in CAN_TU_HOA:
        return f"Cung '{palace_name}' chưa xác định được Thiên Can để phi hóa."

    star_map = _build_star_location_map(chart_data)
    transformations = CAN_TU_HOA[stem]

    lines = [f"💫 **PHÂN TÍCH PHI HÓA TỨ HÓA CỦA CUNG {palace_name.upper()} (Can {stem})**"]
    lines.append(f"_Cung {palace_name} mang Thiên Can {stem}, phát xuất 4 luồng Phi Hóa:_")

    meanings = {
        "Hóa Lộc": "chủ về duyên lành, tình cảm, cơ hội tài lộc, sự hoan hỷ",
        "Hóa Quyền": "chủ về quyền uy, nỗ lực, làm chủ, chi phối, tranh chấp",
        "Hóa Khoa": "chủ về danh tiếng, bằng cấp, quý nhân giải cứu, lịch thiệp",
        "Hóa Kỵ": "chủ về trở ngại, nợ nần, ám ảnh, gánh nặng, vất vả"
    }

    for hua_type in ["Hóa Lộc", "Hóa Quyền", "Hóa Khoa", "Hóa Kỵ"]:
        star = transformations[hua_type]
        dest_palace = star_map.get(star, "Chưa rõ")

        if dest_palace == palace_name:
            lines.append(f"  - **{hua_type}** ({star}): 🔄 **TỰ HÓA** ngay tại cung {palace_name}!")
            lines.append(f"    → Ý nghĩa: {palace_name} Tự {hua_type} — năng lượng bộc phát tại chỗ, {meanings[hua_type]}.")
        else:
            lines.append(f"  - **{hua_type}** ({star}): ✈️ Phi nhập cung **{dest_palace}**")
            lines.append(f"    → Ý nghĩa: Cung {palace_name} đưa {hua_type} sang cung {dest_palace} ({meanings[hua_type]}).")
            if hua_type == "Hóa Kỵ":
                dest_pal_obj = _find_palace(chart_data, dest_palace)
                if dest_pal_obj:
                    opposite_idx = (dest_pal_obj["index"] + 6) % 12
                    opp_pal_obj = _get_palace_by_index(chart_data, opposite_idx)
                    if opp_pal_obj:
                        lines.append(f"    → ⚠️ **Xung chiếu**: Hóa Kỵ tại {dest_palace} XUNG TRỰC TIẾP cung **{opp_pal_obj['name']}**!")

    return "\n".join(lines)


def analyze_full_phi_hoa_table(chart_data: dict) -> str:
    """Tổng hợp bảng Phi Hóa Tứ Hóa của tất cả 12 cung trên lá số."""
    lines = ["🌐 **BẢNG PHÂN TÍCH PHI HÓA TỨ HÓA TOÀN BỘ 12 CUNG**"]
    star_map = _build_star_location_map(chart_data)

    for p in chart_data.get("palaces", []):
        pname = p["name"]
        stem = p.get("heavenly_stem", "")
        if stem in CAN_TU_HOA:
            th = CAN_TU_HOA[stem]
            lines.append(f"\n📌 **Cung {pname} (Can {stem})**:")
            for ht in ["Hóa Lộc", "Hóa Quyền", "Hóa Khoa", "Hóa Kỵ"]:
                star = th[ht]
                dest = star_map.get(star, "?")
                status = "(TỰ HÓA)" if dest == pname else f"→ {dest}"
                lines.append(f"  - {ht}: {star} {status}")

    return "\n".join(lines)


# ────────────────────────── VÒNG THÁI TUẾ (THÁI TUẾ CYCLE) ──────────────────────────

def analyze_vong_thai_tue(chart_data: dict, palace_name: str = "Mệnh") -> str:
    """Phân tích vị trí thế đứng Vòng Thái Tuế cho một cung (Mệnh, Quan Lộc, Tài Bạch...).

    Đánh giá 4 Tam hợp của Vòng Thái Tuế:
    1. Thái Tuế - Quan Phù - Bạch Hổ: Danh chính ngôn thuận, có lập trường, uy danh.
    2. Tuế Phá - Tang Môn - Điếu Khách: Bất mãn, bứt phá, chống đối, mạo hiểm.
    3. Thiếu Dương - Tử Phù - Phúc Đức: Thông minh, sắc sảo, cần biết nhẫn nhịn.
    4. Thiếu Âm - Long Đức - Trực Phù: Nhẫn nại, hòa nhã, chịu thiệt thòi trước.
    """
    target = _find_palace(chart_data, palace_name)
    if not target:
        return f"Không tìm thấy cung '{palace_name}'."

    star = target.get("thai_tue_star", "")
    if not star:
        return f"Cung '{palace_name}' chưa có thông tin Vòng Thái Tuế."

    lines = [f"🐅 **PHÂN TÍCH VÒNG THÁI TUẾ CỦA CUNG {palace_name.upper()}**"]
    lines.append(f"  - **Sao Thái Tuế tọa thủ:** {star}")

    groups = {
        ("Thái Tuế", "Quan Phù", "Bạch Hổ"): (
            "Thái Tuế - Quan Phù - Bạch Hổ",
            "Đứng ở thế **Danh chính ngôn thuận**, chính nghĩa, lập trường kiên định, có uy danh và tiếng nói trọng lượng. Tuy nhiên cần tránh chủ quan cứng nhắc."
        ),
        ("Tuế Phá", "Tang Môn", "Điếu Khách"): (
            "Tuế Phá - Tang Môn - Điếu Khách",
            "Đứng ở thế **Bứt phá & Bất mãn**, không chịu an phận, thích sự thay đổi, đổi mới, cá tính bộc phát mạnh nhưng dễ vất vả, gia tăng áp lực."
        ),
        ("Thiếu Dương", "Tử Phù", "Phúc Đức"): (
            "Thiếu Dương - Tử Phù - Phúc Đức",
            "Đứng ở thế **Thông minh & Sắc sảo**, mưu trí, hăng hái nhanh nhạy nhưng dễ bị lấn lướt khi nóng vội. Cần giữ thái độ khiêm nhường."
        ),
        ("Thiếu Âm", "Long Đức", "Trực Phù"): (
            "Thiếu Âm - Long Đức - Trực Phù",
            "Đứng ở thế **Nhẫn nại & Nhân hậu**, tử tế, hòa nhã. Thường chấp nhận chịu thiệt thòi trước rồi mới thu hoạch sau, có quý nhân phù trợ."
        )
    }

    matched_group = "Vòng Thái Tuế"
    matched_desc = STAR_MEANINGS.get(star, {}).get("meaning", "")

    for stars_tuple, (group_name, group_desc) in groups.items():
        if star in stars_tuple:
            matched_group = group_name
            matched_desc = group_desc
            break

    lines.append(f"  - **Thế đứng Tam Hợp Thái Tuế:** {matched_group}")
    lines.append(f"  - **Đặc tính luận giải:** {matched_desc}")

    return "\n".join(lines)


