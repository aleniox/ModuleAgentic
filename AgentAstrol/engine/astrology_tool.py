"""Interpretation Engine for Tử Vi (Zi Wei Dou Shu) - Rule-based analysis"""
import re
import json
from typing import Optional

# ────────────────────────── STAR KNOWLEDGE BASE ──────────────────────────

STAR_MEANINGS = {
    # --- 14 Chính Tinh ---
    "Tử Vi": {
        "type": "major", "nature": "cát",
        "meaning": "Vua của các sao, chủ về quyền quý, lãnh đạo, sang trọng. Ngự ở cung nào cung đó vững vàng.",
        "at_palace": {
            "Mệnh": "Người có uy quyền, tính trầm ổn, lãnh đạo bẩm sinh.",
            "Quan": "Công danh hiển hách, dễ làm lãnh đạo/quản lý.",
            "Tài": "Tiền bạc ổn định, giàu sang.",
            "Phu": "Vợ/chồng có địa vị, vai vế trong xã hội.",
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
        "type": "major", "nature": "cát",
        "meaning": "Sao về trí tuệ, tư duy, kế hoạch. Chủ về sự thông minh, biến động, hay thay đổi.",
        "at_palace": {
            "Mệnh": "Người thông minh, nhanh trí, thích nghiên cứu, hay suy nghĩ.",
            "Quan": "Hợp với nghề trí óc, khoa học, công nghệ.",
            "Di": "Hay đi xa, đi đây đi đó làm ăn.",
        },
        "combinations": {
            "Cơ Lương": "Thiên Cơ + Thiên Lương: Phúc tinh, thông minh, thích giúp người, hay đi đây đó.",
            "Cơ Cự": "Thiên Cơ + Cự Môn: Tranh luận, thông minh nhưng dễ khẩu thiệt.",
            "Cơ Nguyệt": "Thiên Cơ + Thái Âm: Mưu trí, nhạy cảm, hợp nghề văn/ngoại giao.",
        }
    },
    "Thái Dương": {
        "type": "major", "nature": "cát",
        "meaning": "Sao Mặt Trời, chủ về sự sáng sủa, công khai, nam tính, quý nhân.",
        "at_palace": {
            "Mệnh": "Người sáng sủa, hào phóng, nhiệt tình, thích giúp đỡ người khác.",
            "Quan": "Công danh sáng sủa, hợp chính trị, giáo dục.",
            "Tật": "Ở cung Tật gốc miếu: mắt kém. Hãm: bệnh về tim/tim mạch.",
        },
        "combinations": {
            "Nhật Nguyệt": "Thái Dương + Thái Âm: Sáng suốt, công tư phân minh, vợ chồng hòa hợp.",
            "Nhật Lương": "Thái Dương + Thiên Lương: Phước lộc song toàn, làm việc thiện, tuổi già an nhàn.",
        }
    },
    "Vũ Khúc": {
        "type": "major", "nature": "cát",
        "meaning": "Sao về tài chính, võ nghiệp, kim tiền. Cứng rắn, nguyên tắc.",
        "at_palace": {
            "Mệnh": "Người cương trực, giỏi tài chính, làm việc nguyên tắc.",
            "Tài": "Tiền bạc tốt, giỏi đầu tư, kinh doanh.",
            "Quan": "Hợp ngành tài chính, ngân hàng, quân đội, luật pháp.",
        },
        "combinations": {
            "Vũ Sát": "Vũ Khúc + Thất Sát: Uy dũng, liều lĩnh, dễ giàu nhanh nhưng cũng dễ mất.",
            "Vũ Tham": "Vũ Khúc + Tham Lang: Tài năng nghệ thuật hoặc tài chính mạo hiểm, có quyền lực.",
            "Vũ Phủ": "Vũ Khúc + Thiên Phủ: Tài chính vững chắc, biết giữ của.",
        }
    },
    "Thiên Đồng": {
        "type": "major", "nature": "cát",
        "meaning": "Sao phúc tinh, chủ về hòa hợp, trẻ trung, phúc đức.",
        "at_palace": {
            "Mệnh": "Người hiền hòa, trẻ lâu, dễ gần, được quý nhân phù trợ.",
            "Phúc": "Phúc đức dồi dào, tuổi già an hưởng.",
            "Tử": "Con cái ngoan hiền, dễ nuôi.",
        },
        "combinations": {
            "Đồng Lương": "Thiên Đồng + Thiên Lương: Phúc tinh chiếu mệnh, cuộc đời bình an, có quý nhân giúp đỡ.",
            "Đồng Kỵ": "Thiên Đồng + Hóa Kỵ: Phúc giảm, phiền não nhiều hơn.",
        }
    },
    "Liêm Trinh": {
        "type": "major", "nature": "bán cát bán hung",
        "meaning": "Sao tượng trưng cho sự nghiêm khắc, hình phạt, tù ngục, nhưng cũng có thể là chức vụ lớn.",
        "at_palace": {
            "Mệnh": "Người cẩn thận, đa nghi, cương trực, làm kỷ luật hình pháp tốt.",
            "Quan": "Hợp ngành cảnh sát, quân đội, tòa án, kiểm toán.",
            "Tử": "Con muộn, hoặc cứng đầu, hay đau ốm.",
        },
        "combinations": {
            "Liêm Sát": "Liêm Trinh + Thất Sát: Hình hung, tù ngục nếu gặp thêm hung sát.",
            "Liêm Phá": "Liêm Trinh + Phá Quân: Thay đổi lớn trong cuộc đời, có những bước ngoặt.",
            "Liêm Tướng": "Liêm Trinh + Thiên Tướng: Quyền uy trong lĩnh vực kỷ luật.",
        }
    },
    "Thiên Phủ": {
        "type": "major", "nature": "cát",
        "meaning": "Sao về sự ổn định, kho tàng, bảo thủ, an toàn.",
        "at_palace": {
            "Mệnh": "Người trầm ổn, bảo thủ, biết giữ gìn, sống nội tâm.",
            "Điền": "Nhà cửa bền vững, có nhiều bất động sản.",
            "Tài": "Tiền bạc ổn định, biết tiết kiệm, không phung phí.",
        },
        "combinations": {
            "Phủ Tướng": "Thiên Phủ + Thiên Tướng: Ổn định, có uy tín, hợp quản lý.",
            "Phủ Sát": "Thiên Phủ + Thất Sát: Trong ổn định có phá cách, liều lĩnh hơn.",
        }
    },
    "Thái Âm": {
        "type": "major", "nature": "cát",
        "meaning": "Sao Mặt Trăng, chủ về sự dịu dàng, nữ tính, giàu cảm xúc, tài chính.",
        "at_palace": {
            "Mệnh": "Người dịu dàng, tế nhị, giàu tình cảm, có năng khiếu nghệ thuật.",
            "Tài": "Tiền bạc âm thầm, nhiều hơn bề ngoài.",
            "Điền": "Nhà cửa đẹp, có thể có nhiều nhà.",
        },
        "combinations": {
            "Nguyệt Lương": "Thái Âm + Thiên Lương: Phước đức vẹn toàn, an nhàn.",
            "Cơ Nguyệt": "Thiên Cơ + Thái Âm: Mưu trí, tài ngoại giao.",
        }
    },
    "Tham Lang": {
        "type": "major", "nature": "bán cát bán hung",
        "meaning": "Sao về dục vọng, nghệ thuật, giải trí, ăn chơi. Khi hãm thì mưu mô, khi miếu thì tài hoa.",
        "at_palace": {
            "Mệnh": "Người đa tài, thích nghệ thuật, xã giao rộng, có năng khiếu.",
            "Tài": "Tiền bạc có từ giao tế, kinh doanh mạo hiểm.",
            "Phu": "Dễ có nhiều mối quan hệ tình cảm.",
        },
        "combinations": {
            "Tham Vũ": "Tham Lang + Vũ Khúc: Tài năng đa diện, có thể giàu hoặc phá sản.",
            "Tham Sát": "Tham Lang + Thất Sát: Mưu lược, làm lớn, dám nghĩ dám làm.",
            "Tham Hỏa": "Tham Lang + Hỏa Tinh: Phát nhanh, thăng tiến nhanh nhưng cũng dễ đổ.",
        }
    },
    "Cự Môn": {
        "type": "major", "nature": "bán cát bán hung",
        "meaning": "Sao về miệng lưỡi, tranh luận, trí tuệ. Chủ về sự huyền bí, nghiên cứu.",
        "at_palace": {
            "Mệnh": "Người ăn nói giỏi, hợp nghề luật sư, MC, tư vấn. Nhưng dễ khẩu thiệt.",
            "Tài": "Tiền bạc từ giao tiếp, môi giới.",
            "Phu": "Vợ/chồng hay nói, dễ có mâu thuẫn bằng lời.",
        },
        "combinations": {
            "Cự Cơ": "Cự Môn + Thiên Cơ: Hùng biện, thông minh, học rộng.",
            "Cự Nhật": "Cự Môn + Thái Dương: Miệng lưỡi sáng suốt, hợp làm chính trị.",
        }
    },
    "Thiên Tướng": {
        "type": "major", "nature": "cát",
        "meaning": "Sao tướng tinh, chủ về uy nghi, lãnh đạo, phụ tá, tổ chức.",
        "at_palace": {
            "Mệnh": "Người uy nghi, có tài tổ chức, làm việc có nguyên tắc.",
            "Quan": "Hợp làm quản lý, tổ chức, điều hành.",
            "Phu": "Vợ/chồng biết lo toan.",
        }
    },
    "Thất Sát": {
        "type": "major", "nature": "hung (nhưng tái tạo)",
        "meaning": "Sao tướng quân, chủ về uy quyền, sát phạt, thay đổi, dũng mãnh.",
        "at_palace": {
            "Mệnh": "Người cương nghị, mạnh mẽ, quyết đoán, dám làm.",
            "Quan": "Hợp ngành võ, cảnh sát, thể thao, xây dựng.",
            "Tật": "Cẩn thận về tai nạn, giải phẫu.",
        },
        "combinations": {
            "Sát Phá Lang": "Bộ sao cách mạng: Thất Sát + Phá Quân + Tham Lang. Cuộc đời thăng trầm, thay đổi lớn.",

        }
    },
    "Phá Quân": {
        "type": "major", "nature": "hung (nhưng đổi mới)",
        "meaning": "Sao phá hoại để xây dựng lại, chủ về thay đổi mạnh, phiêu lưu.",
        "at_palace": {
            "Mệnh": "Người ưa thay đổi, không chịu an phận, thích đi xa, mạo hiểm.",
            "Tài": "Tiền đến nhanh đi nhanh, phá rồi tạo lại.",
            "Phu": "Hôn nhân dễ đổ vỡ hoặc khó khăn.",
        }
    },
    "Thiên Lương": {
        "type": "major", "nature": "cát",
        "meaning": "Sao phúc, chủ về tuổi thọ, trí tuệ, phúc đức, thích giúp đời.",
        "at_palace": {
            "Mệnh": "Người nhân hậu, thích giúp người, sống chuẩn mực, có quý nhân.",
            "Phúc": "Phúc đức lớn, sống thọ, con cháu hưởng.",
            "Tật": "Ít bệnh nặng, nếu có bệnh cũng vượt qua dễ.",
            "Di": "Ra ngoài gặp quý nhân, hay đi xa.",
        },
        "combinations": {
            "Cơ Lương": "Thiên Cơ + Thiên Lương: Bộ sao phúc tinh, thông minh.",
            "Âm Lương": "Thái Âm + Thiên Lương: An nhàn, hưởng phúc.",
            "Dương Lương": "Thái Dương + Thiên Lương: Phúc đức, sáng suốt.",
            "Đồng Lương": "Thiên Đồng + Thiên Lương: Trọn đời bình an.",
        }
    },
    "Tả Phụ": {"type": "minor", "nature": "cát", "meaning": "Sao phụ tá, quý nhân, giúp đỡ, hỗ trợ."},
    "Hữu Bật": {"type": "minor", "nature": "cát", "meaning": "Sao phụ trợ, có người nâng đỡ, hợp tác."},
    "Văn Khúc": {"type": "minor", "nature": "cát", "meaning": "Sao văn tinh, tài hoa, nghệ thuật, chứng chỉ, bằng cấp."},
    "Văn Xương": {"type": "minor", "nature": "cát", "meaning": "Sao văn tinh, thông minh, học giỏi, thi cử đỗ đạt."},
    "Thiên Khôi": {"type": "minor", "nature": "cát", "meaning": "Sao quý nhân, được người cấp trên giúp đỡ."},
    "Thiên Việt": {"type": "minor", "nature": "cát", "meaning": "Sao quý nhân, được cấp dưới hoặc bạn bè giúp."},
    "Kình Dương": {"type": "minor", "nature": "hung", "meaning": "Sao sát tinh, chủ về sự cọ sát, khó khăn, kiện tụng."},
    "Đà La": {"type": "minor", "nature": "hung", "meaning": "Sao sát tinh, chủ về sự dây dưa, nợ nần, nghiệp chướng."},
    "Hỏa Tinh": {"type": "minor", "nature": "hung", "meaning": "Hỏa sát tinh, chủ nóng nảy, trực tiếp, tai nạn hỏa hoạn."},
    "Linh Tinh": {"type": "minor", "nature": "hung", "meaning": "Hỏa sát tinh âm thầm, chủ sự phiền muộn, bệnh tật kéo dài."},
    "Địa Không": {"type": "minor", "nature": "hung", "meaning": "Không sát tinh, chủ hư không, ảo tưởng, thất thoát."},
    "Địa Kiếp": {"type": "minor", "nature": "hung", "meaning": "Kiếp sát tinh, chủ tai ương, cướp đoạt, mất mát bất ngờ."},
    "Lộc Tồn": {"type": "minor", "nature": "cát", "meaning": "Sao lộc, tiền bạc, kinh tế ổn định."},
    "Thiên Mã": {"type": "minor", "nature": "cát", "meaning": "Sao di chuyển, hay đi xa, năng động."},
    "Hồng Loan": {"type": "minor", "nature": "cát", "meaning": "Sao tình duyên, hôn nhân, đào hoa."},
    "Thiên Hỷ": {"type": "minor", "nature": "cát", "meaning": "Sao hỷ tín, tin vui, kết hôn, sinh nở."},
    "Thiên Khốc": {"type": "minor", "nature": "hung", "meaning": "Sao khóc, buồn phiền, chuyện tang ma."},
    "Thiên Hư": {"type": "minor", "nature": "hung", "meaning": "Sao hư ảo, thất vọng, hão huyền."},
    "Hóa Lộc": {"type": "hua", "nature": "cát", "meaning": "Hóa Lộc: Tài lộc, may mắn, tăng cường phúc khí cho bản tinh."},
    "Hóa Quyền": {"type": "hua", "nature": "cát", "meaning": "Hóa Quyền: Quyền lực, địa vị, năng lực kiểm soát."},
    "Hóa Khoa": {"type": "hua", "nature": "cát", "meaning": "Hóa Khoa: Học vấn, danh tiếng, bằng cấp, thi cử."},
    "Hóa Kỵ": {"type": "hua", "nature": "hung", "meaning": "Hóa Kỵ: Tai họa, trở ngại, bệnh tật, nợ nần, giảm tính tốt của sao."},
}

PALACE_MEANINGS = {
    "Mệnh": {
        "name": "Mệnh",
        "meaning": "Đại diện bản thân, tính cách, khí chất, vận mệnh tổng thể.",
        "rules": [
            "Cung này có chính tinh miếu/hãm quyết định tính cách và vận mệnh.",
            "Có sát tinh (Kình Dương, Đà La, Hỏa, Linh, Không, Kiếp): cuộc đời nhiều sóng gió.",
            "Có cát tinh (Khôi, Việt, Xương, Khúc, Tả, Hữu): thông minh, có quý nhân.",
        ]
    },
    "Huynh Đệ": {
        "name": "Huynh Đệ",
        "meaning": "Anh chị em, bạn bè thân thiết, sự giúp đỡ từ người thân.",
        "rules": [
            "Cát tinh nhiều: anh chị em hòa thuận, có người thành đạt.",
            "Hung tinh nhiều: anh chị em bất hòa, ít có người giúp.",
            "Sát tinh hội: anh chị em có người gặp nạn hoặc ly tán.",
        ]
    },
    "Phu Thê": {
        "name": "Phu Thê",
        "meaning": "Hôn nhân, vợ/chồng, quan hệ tình cảm, người bạn đời.",
        "rules": [
            "Mệnh có Tham Lang, Hồng Loan, Thiên Hỷ: dễ có nhiều mối tình.",
            "Phá Quân ở Phu Thê: hôn nhân dễ đổ vỡ hoặc kết hôn muộn.",
            "Cát tinh hội nhiều: hôn nhân tốt đẹp.",
            "Kình Dương/Đà La ở Phu Thê: vợ/chồng hay cãi vã.",
            "Tứ Hóa có Hóa Kỵ ở Phu Thê: tình cảm nhiều phiền muộn.",
        ]
    },
    "Tử Nữ": {
        "name": "Tử Nữ",
        "meaning": "Con cái, sự sinh nở, nuôi dạy con, tình cảm với con.",
        "rules": [
            "Tử Vi, Thiên Phủ: con cái thành đạt, sang trọng.",
            "Thất Sát, Phá Quân: con khó nuôi, cứng đầu.",
            "Cát tinh: con ngoan, thành công.",
            "Hung tinh: con hư hoặc ốm yếu.",
        ]
    },
    "Tài Bạch": {
        "name": "Tài Bạch",
        "meaning": "Tiền bạc, tài chính, cách kiếm tiền, sự giàu nghèo.",
        "rules": [
            "Vũ Khúc, Lộc Tồn: tài năng về tài chính, giàu có.",
            "Tham Lang: tiền từ giao tế, kinh doanh.",
            "Hóa Lộc: hưởng tài lộc tốt.",
            "Không Kiếp tài đến nhanh đi nhanh.",
            "Kình Đà có tiền nhưng dễ có nợ nần.",
        ]
    },
    "Tật Ách": {
        "name": "Tật Ách",
        "meaning": "Sức khỏe, bệnh tật, tai nạn, sự an nguy.",
        "rules": [
            "Thái Dương: bệnh về tim, mắt.",
            "Liêm Trinh: bệnh hiểm nghèo, kiện tụng.",
            "Cự Môn: bệnh tiêu hóa, đường ruột.",
            "Sát tinh nhiều: hay ốm, cẩn thận tai nạn.",
            "Thiên Lương, Thiên Đồng: ít bệnh nặng.",
        ]
    },
    "Thiên Di": {
        "name": "Thiên Di",
        "meaning": "Xuất ngoại, công tác xa, di dân, may mắn khi ra ngoài.",
        "rules": [
            "Thiên Mã: hay dịch chuyển, đi đây đi đó.",
            "Cát tinh: ra ngoài may mắn, gặp quý nhân.",
            "Hung tinh: ra ngoài dễ bị tai nạn hoặc thua thiệt.",
            "Mệnh xung (xấu) thì ở quê còn hơn đi xa.",
        ]
    },
    "Giao Hữu": {
        "name": "Giao Hữu",
        "meaning": "Bạn bè, đồng nghiệp, cấp dưới, các mối quan hệ xã hội.",
        "rules": [
            "Tả Hữu, Khôi Việt: bạn tốt, có người giúp.",
            "Kình Đà, Hỏa Linh: bạn bè phản bội hoặc đố kỵ.",
            "Tham Lang: bạn bè nhiều nhưng ít tri kỷ.",
        ]
    },
    "Quan Lộc": {
        "name": "Quan Lộc",
        "meaning": "Công danh, sự nghiệp, chức vụ, nghề nghiệp, thành công.",
        "rules": [
            "Tử Vi, Thiên Tướng: quyền cao chức trọng.",
            "Vũ Khúc: lĩnh vực tài chính.",
            "Thất Sát: quân đội, công an, thể thao.",
            "Liêm Trinh: kỷ luật, pháp luật.",
            "Xương Khúc: văn nghiệp, giáo dục.",
        ]
    },
    "Điền Trạch": {
        "name": "Điền Trạch",
        "meaning": "Nhà cửa, đất đai, bất động sản, nơi ở, tổ tiên.",
        "rules": [
            "Thiên Phủ: nhà cửa vững bền.",
            "Tử Vi: nhà cao cửa rộng.",
            "Tham Lang: nhà gần nơi ăn chơi, đền chùa.",
        ]
    },
    "Phúc Đức": {
        "name": "Phúc Đức",
        "meaning": "Phúc phần, tuổi thọ, tâm linh, tổ tiên phù trợ, đời sống tinh thần.",
        "rules": [
            "Thiên Lương: phúc đức lớn, sống thọ.",
            "Thiên Đồng: an nhàn, phúc khí.",
            "Hung tinh nhiều: phúc mỏng, tổ tiên ít phù trợ.",
        ]
    },
    "Phụ Mẫu": {
        "name": "Phụ Mẫu",
        "meaning": "Cha mẹ, ông bà, dòng họ, truyền thống gia đình, tuổi thơ.",
        "rules": [
            "Cát tinh: cha mẹ tốt, được thừa hưởng nhiều.",
            "Hung tinh: cha mẹ khắc hoặc mất sớm.",
            "Hóa Kỵ: cha mẹ vất vả hoặc mất sớm.",
        ]
    },
}

# ────────────────────────── HELPERS ──────────────────────────

def _find_palace(chart_data: dict, palace_name: str) -> Optional[dict]:
    for p in chart_data.get("palaces", []):
        if p["name"].lower() == palace_name.lower():
            return p
    return None


def _get_star_names(palace: dict) -> list:
    names = []
    for s in palace.get("major_stars", []):
        n = s["name"]
        names.append(n.split(" [")[0] if "[" in n else n)
    for s in palace.get("other_major_stars", []):
        n = s["name"]
        names.append(n.split(" [")[0] if "[" in n else n)
    for s in palace.get("minor_stars", []):
        n = s["name"]
        names.append(n.split(" [")[0] if "[" in n else n)
    return names


def _get_major_star_names(palace: dict) -> list:
    """Get major star names, stripping transformation suffixes."""
    raw = [s["name"] for s in palace.get("major_stars", [])]
    return [n.split(" [")[0] if "[" in n else n for n in raw]


def _find_transformation(chart_data: dict) -> Optional[dict]:
    """Find Hóa Lộc, Hóa Quyền, Hóa Khoa, Hóa Kỵ across all palaces."""
    result = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = s.get("name", "")
            if "[" in name:
                raw_name = name.split(" [")[0]
                hua = name.split("[")[1].rstrip("]")
                result[hua] = {"star": raw_name, "palace": p["name"]}
    return result if result else None


# ────────────────────────── ANALYSIS TOOLS ──────────────────────────

def analyze_palace_detail(chart_data: dict, palace_name: str = "Mệnh") -> str:
    """Phân tích chi tiết một cung cụ thể trên lá số.

    Args:
        chart_data: Dữ liệu lá số dạng dict.
        palace_name: Tên cung cần phân tích (mặc định Mệnh).
    """
    palace = _find_palace(chart_data, palace_name)
    if not palace:
        return f"Không tìm thấy cung '{palace_name}'."

    info = PALACE_MEANINGS.get(palace_name, {"meaning": "?", "rules": []})
    lines = [f"📋 **Phân tích cung {palace_name}**"]
    lines.append(f"_Ý nghĩa: {info['meaning']}_")

    major = _get_major_star_names(palace)
    all_stars = _get_star_names(palace)

    # Clean star names (strip [Hóa Lộc] etc.)
    major_clean = [s.split(" [")[0] if "[" in s else s for s in major]

    if major_clean:
        lines.append(f"\n**Chính tinh:** {', '.join(major_clean)}")
        for star_name in major_clean:
            if star_name in STAR_MEANINGS:
                sm = STAR_MEANINGS[star_name]
                meaning = sm.get("at_palace", {}).get(palace_name, sm["meaning"])
                lines.append(f"  - **{star_name}**: {meaning}")
                for combo_name, combo_meaning in sm.get("combinations", {}).items():
                    all_combo_stars = set(re.split(r'[\s+]', combo_name))
                    if all(name in major or name in all_stars for name in all_combo_stars):
                        lines.append(f"    → Bộ: _{combo_meaning}_")
    else:
        lines.append("\n**Vô chính diệu** (không có chính tinh)")
        lines.append("  - Cung này mượn sao từ cung đối xứng (xung chiếu) để luận.")

    minor_stars = palace.get("minor_stars", [])
    if minor_stars:
        minor_names = [s["name"].split(" [")[0] if "[" in s["name"] else s["name"] for s in minor_stars]
        lines.append(f"\n**Phụ tinh:** {', '.join(minor_names)}")
        for sn in minor_names:
            if sn in STAR_MEANINGS:
                lines.append(f"  - **{sn}**: {STAR_MEANINGS[sn]['meaning']}")

    lines.append(f"\n**Luận giải cơ bản:**")
    for rule in info.get("rules", []):
        lines.append(f"  - {rule}")

    # Tứ Hóa analysis for this palace
    hua_info = _find_transformation(chart_data)
    if hua_info:
        for hua_type, data in hua_info.items():
            if data["palace"].lower() == palace_name.lower():
                if hua_type in STAR_MEANINGS:
                    lines.append(f"\n  → {STAR_MEANINGS[hua_type]['meaning']} (tại {data['star']})")

    return "\n".join(lines)


def analyze_star_combinations(chart_data: dict) -> str:
    """Phân tích các bộ sao đặc biệt và tương tác giữa các sao trong lá số.

    Các bộ sao nổi tiếng: Tử Phủ Vũ Tướng (đại quý), Sát Phá Lang (cách mạng),
    Cơ Nguyệt Đồng Lương (hiền lương), v.v.
    """
    lines = ["📋 **Phân tích bộ sao & tương tác**"]

    # Map 14 chính tinh
    all_major = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = s["name"].split(" [")[0] if "[" in s["name"] else s["name"]
            all_major[name] = p["name"]

    major_names = list(all_major.keys())

    # Famous combinations
    famous_combos = {
        "Tử Phủ Vũ Tướng": ["Tử Vi", "Thiên Phủ", "Vũ Khúc", "Thiên Tướng"],
        "Sát Phá Lang": ["Thất Sát", "Phá Quân", "Tham Lang"],
        "Cơ Nguyệt Đồng Lương": ["Thiên Cơ", "Thái Âm", "Thiên Đồng", "Thiên Lương"],
        "Tử Sát": ["Tử Vi", "Thất Sát"],
        "Tử Phá": ["Tử Vi", "Phá Quân"],
        "Tử Tham": ["Tử Vi", "Tham Lang"],
        "Vũ Sát": ["Vũ Khúc", "Thất Sát"],
        "Liêm Phá": ["Liêm Trinh", "Phá Quân"],
        "Liêm Sát": ["Liêm Trinh", "Thất Sát"],
    }

    found_combos = []
    for combo_name, stars_needed in famous_combos.items():
        if all(s in major_names for s in stars_needed):
            locations = ", ".join(f"{s}({all_major.get(s, '?')})" for s in stars_needed)
            found_combos.append(f"  - **{combo_name}**: {locations}")
            info_key = combo_name.replace(" ", "")
            for star_name in stars_needed:
                if star_name in STAR_MEANINGS:
                    combo_info = STAR_MEANINGS[star_name].get("combinations", {}).get(info_key, "")
                    if combo_info:
                        found_combos.append(f"    → {combo_info}")

    if found_combos:
        lines.append("\n**Bộ sao nổi bật:**")
        lines.extend(found_combos)

    # Palace interaction analysis
    lines.append("\n**Tương tác cung - sao:**")
    for star, palace in all_major.items():
        if star in STAR_MEANINGS:
            sm = STAR_MEANINGS[star]
            pal_meaning = sm.get("at_palace", {}).get(palace, "")
            if pal_meaning:
                lines.append(f"  - **{star}** ở **{palace}**: {pal_meaning}")

    # Tứ Hóa
    hua_info = _find_transformation(chart_data)
    if hua_info:
        lines.append("\n**Tứ Hóa:**")
        for hua_type in ["Hóa Lộc", "Hóa Quyền", "Hóa Khoa", "Hóa Kỵ"]:
            if hua_type in hua_info:
                data = hua_info[hua_type]
                meaning = STAR_MEANINGS.get(hua_type, {}).get("meaning", "")
                lines.append(f"  - **{hua_type}** tại **{data['star']}** (cung {data['palace']}): {meaning}")
            else:
                lines.append(f"  - **{hua_type}**: Không có")

    if not found_combos:
        lines.append("\n_Không tìm thấy bộ sao đặc biệt nổi bật._")

    return "\n".join(lines)


def analyze_star_strength(chart_data: dict) -> str:
    """Phân tích sức mạnh sao (miếu/hãm) và tương quan âm dương, ngũ hành.

    Sao miếu địa hoặc vượng địa thì phát huy tối đa năng lượng tốt,
    nếu hãm địa thì tốt giảm, xấu tăng.
    """
    lines = ["📋 **Phân tích cường độ sao (Miếu - Vượng - Đắc - Hãm)**"]

    bright_map = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = s["name"].split(" [")[0] if "[" in s["name"] else s["name"]
            bright = s.get("brightness", "")
            bright_map[name] = {"palace": p["name"], "brightness": bright}

    if not bright_map:
        return "Không có dữ liệu về sao."

    for star, info in bright_map.items():
        lines.append(f"  - **{star}** (cung {info['palace']}): _{info['brightness']}_")

    lines.append("\n**Nhận xét nhanh:**")
    for star, info in bright_map.items():
        b = info["brightness"]
        if b in ("miếu", "vượng", "đắc"):
            lines.append(f"  - {star}: Vị trí đẹp, phát huy tốt.")
        elif b == "hãm":
            lines.append(f"  - {star}: Hãm địa, giảm tốt/ tăng xấu, cẩn thận.")

    return "\n".join(lines)


def analyze_five_elements(chart_data: dict) -> str:
    """Phân tích ngũ hành - Cục và tương sinh tương khắc với Mệnh.

    Dựa trên bản mệnh (nạp âm ngũ hành của niên trụ)
    và Cục (Thủy Nhị, Mộc Tam, Kim Tứ, Thổ Ngũ, Hỏa Lục).
    """
    lines = ["📋 **Phân tích Ngũ hành - Cục**"]

    cuc = chart_data.get("five_elements_class", "")
    four_pillars = chart_data.get("four_pillars", "")

    lines.append(f"  - Tứ trụ: {four_pillars}")
    lines.append(f"  - Cục: {cuc}")

    # Element mapping
    element_map = {
        "Thủy Nhị Cục": "Thủy",
        "Mộc Tam Cục": "Mộc",
        "Kim Tứ Cục": "Kim",
        "Thổ Ngũ Cục": "Thổ",
        "Hỏa Lục Cục": "Hỏa",
    }

    cuc_element = ""
    for k, v in element_map.items():
        if k in cuc:
            cuc_element = v
            break

    if not cuc_element:
        return "\n".join(lines) + "\n_Không xác định được ngũ hành Cục._"

    lines.append(f"  - Mệnh Cục thuộc hành: **{cuc_element}**")
    lines.append("")

    sinh_khắc_map = {
        ("Mộc", "Thủy"): "Thủy sinh Mộc (tốt)",
        ("Mộc", "Hỏa"): "Mộc sinh Hỏa (tốt)",
        ("Hỏa", "Thổ"): "Hỏa sinh Thổ (tốt)",
        ("Thổ", "Kim"): "Thổ sinh Kim (tốt)",
        ("Kim", "Thủy"): "Kim sinh Thủy (tốt)",
        ("Thủy", "Mộc"): "Thủy sinh Mộc (tốt)",
        ("Mộc", "Thổ"): "Mộc khắc Thổ (xấu)",
        ("Thổ", "Thủy"): "Thổ khắc Thủy (xấu)",
        ("Thủy", "Hỏa"): "Thủy khắc Hỏa (xấu)",
        ("Hỏa", "Kim"): "Hỏa khắc Kim (xấu)",
        ("Kim", "Mộc"): "Kim khắc Mộc (xấu)",
    }

	# Element associations from palaces
    palace_elements = {
        "Mệnh": cuc_element,
        # The four pillars also contain element info
    }

    # Get all major star elements from the stars
    star_elements = {
        "Tử Vi": "Thổ", "Thiên Cơ": "Mộc", "Thái Dương": "Hỏa",
        "Vũ Khúc": "Kim", "Thiên Đồng": "Thủy", "Liêm Trinh": "Hỏa",
        "Thiên Phủ": "Thổ", "Thái Âm": "Thủy", "Tham Lang": "Mộc",
        "Cự Môn": "Thủy", "Thiên Tướng": "Thủy", "Thất Sát": "Kim",
        "Phá Quân": "Thủy", "Thiên Lương": "Mộc",
    }

    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = s["name"].split(" [")[0] if "[" in s["name"] else s["name"]
            palace_name = p["name"]
            star_el = star_elements.get(name)
            if star_el and star_el != cuc_element:
                key = (cuc_element, star_el) if cuc_element else None
                key2 = (star_el, cuc_element) if cuc_element else None
                relation = sinh_khắc_map.get(key, sinh_khắc_map.get(key2, "bình hòa"))
                lines.append(f"  - **{name}** (hành {star_el}) ở cung {palace_name}: {relation} với Cục (hành {cuc_element})")

    return "\n".join(lines)


def analyze_period(chart_data: dict, age: int = 30) -> str:
    """Phân tích đại hạn (vận hạn 10 năm) dựa trên tuổi hiện tại.

    Lưu ý: Đây là phân tích cơ bản, đại hạn chính xác cần tính
    từ cục và vị trí cung Mệnh.
    """
    lines = [f"📋 **Phân tích vận hạn (tuổi {age})**"]
    lines.append("_Lưu ý: Phân tích đại hạn cơ bản. Để chính xác cần biết Cục và vòng đại hạn._")

    cuc = chart_data.get("five_elements_class", "")
    cuc_number = {"Thủy Nhị Cục": 2, "Mộc Tam Cục": 3, "Kim Tứ Cục": 4,
                  "Thổ Ngũ Cục": 5, "Hỏa Lục Cục": 6}
    cuc_val = 0
    for k, v in cuc_number.items():
        if k in cuc:
            cuc_val = v
            break

    approx_life = cuc_val * 12
    current_period = age // 10 if age > 0 else 0
    lines.append(f"  - Cục: {cuc} (số {cuc_val}) -> Tuổi thọ tham khảo: ~{approx_life} tuổi")
    lines.append(f"  - Tuổi hiện tại: {age} -> Đại hạn thứ {current_period + 1}")

    # Simplified palace mapping for age ranges (dương nam/âm nữ: thuận, âm nam/dương nữ: nghịch)
    # This is simplified; proper calculation requires gender/year
    soul_palace_name = chart_data.get("soul_palace", {}).get("name", "Mệnh")
    palace_order = ["Mệnh", "Huynh Đệ", "Phu Thê", "Tử Nữ", "Tài Bạch",
                    "Tật Ách", "Thiên Di", "Giao Hữu", "Quan Lộc",
                    "Điền Trạch", "Phúc Đức", "Phụ Mẫu"]

    period_palace_idx = current_period % 12
    period_palace = palace_order[period_palace_idx] if period_palace_idx < len(palace_order) else "Mệnh"

    lines.append(f"  - Cung đại hạn hiện tại: **{period_palace}**")
    palace_data = _find_palace(chart_data, period_palace)
    if palace_data:
        major = _get_major_star_names(palace_data)
        if major:
            lines.append(f"  - Chính tinh trong cung: {', '.join(major)}")
            for sn in major:
                if sn in STAR_MEANINGS:
                    pal_meaning = STAR_MEANINGS[sn].get("at_palace", {}).get(period_palace, "")
                    lines.append(f"    → {sn}: {pal_meaning or STAR_MEANINGS[sn]['meaning']}")
        else:
            lines.append("  - Vô chính diệu (xem xung chiếu)")

        minor = [s["name"] for s in palace_data.get("minor_stars", [])]
        if minor:
            lines.append(f"  - Phụ tinh: {', '.join(minor)}")

    return "\n".join(lines)


def analyze_self(chart_data: dict) -> str:
    """Tổng hợp phân tích toàn diện lá số: Mệnh, Tứ Hóa, Cục, Bộ sao, Cường độ, và tương tác.

    Đây là công cụ phân tích tổng hợp, trả về đầy đủ các luận giải chi tiết.
    """
    parts = [
        "==========================================",
        "🔮  LUẬN GIẢI LÁ SỐ TỬ VI - PHÂN TÍCH TỔNG HỢP",
        "==========================================",
        analyze_palace_detail(chart_data, "Mệnh"),
        "",
        analyze_star_combinations(chart_data),
        "",
        analyze_star_strength(chart_data),
        "",
        analyze_five_elements(chart_data),
        "",
    ]

    for palace_name in ["Phu Thê", "Tài Bạch", "Quan Lộc", "Phúc Đức", "Huynh Đệ",
                         "Tử Nữ", "Tật Ách", "Điền Trạch", "Thiên Di", "Giao Hữu", "Phụ Mẫu"]:
        parts.append("")
        parts.append(analyze_palace_detail(chart_data, palace_name))

    return "\n".join(parts)


def analyze_search_terms(chart_data: dict) -> str:
    """Tạo từ khóa tìm kiếm trên internet dựa trên lá số.

    Trả về các câu query để tra cứu thêm thông tin luận giải từ web.
    """
    terms = []

    major_names = set()
    palace_map = {}
    for p in chart_data.get("palaces", []):
        for s in p.get("major_stars", []):
            name = s["name"].split(" [")[0] if "[" in s["name"] else s["name"]
            major_names.add(name)
            palace_map.setdefault(name, []).append(p["name"])

    # Tổ hợp đặc biệt
    if {"Tử Vi", "Thiên Phủ", "Vũ Khúc", "Thiên Tướng"}.issubset(major_names):
        terms.append("Tử Phủ Vũ Tướng cách cục luận giải")
    if {"Thất Sát", "Phá Quân", "Tham Lang"}.issubset(major_names):
        terms.append("Sát Phá Lang cách cục tử vi")
    if {"Thiên Cơ", "Thái Âm", "Thiên Đồng", "Thiên Lương"}.issubset(major_names):
        terms.append("Cơ Nguyệt Đồng Lương cách cục")

    # Sao đặc biệt
    for star in major_names:
        terms.append(f"Ý nghĩa sao {star} trong tử vi")
        pal_names = palace_map.get(star, [])
        for pn in pal_names:
            terms.append(f"{star} ở cung {pn} tử vi")

    cuc = chart_data.get("five_elements_class", "")
    if cuc:
        terms.append(f"{cuc} trong tử vi ý nghĩa")

    soul = chart_data.get("soul_palace", {}).get("name", "")
    body = chart_data.get("body_palace", {}).get("name", "")
    if soul:
        terms.append(f"Mệnh tại {soul} tử vi")
    if body:
        terms.append(f"Thân tại {body} tử vi")

    return json.dumps({"search_terms": list(set(terms))}, ensure_ascii=False, indent=2)


def analyze_extra_palace(chart_data: dict, palace_name: str) -> str:
    """Phân tích một cung bất kỳ với thông tin chi tiết hơn.

    Args:
        chart_data: Dữ liệu lá số dạng dict.
        palace_name: Tên cung cần xem (ví dụ: Phu Thê, Tài Bạch...)
    """
    return analyze_palace_detail(chart_data, palace_name)
