import os
import json
import re

class BoQuetExtension:
    def __init__(self, duong_dan_cau_hinh="config.json"):
        self.duong_dan_cau_hinh = duong_dan_cau_hinh
        self.duong_dan_appdata = os.environ.get("LOCALAPPDATA", "")
        self.duong_dan_userprofile = os.environ.get("USERPROFILE", "")

        # Tập từ khóa nhận diện các công cụ hỗ trợ AI / Tra cứu tự động
        self.tu_khoa_ai = [
            "copilot", "chatgpt", "openai", "gemini", "claude", 
            "deepseek", "codeium", "tabnine", "blackbox", "ai assistant",
            "intellicode", "supermaven", "cursor", "ask ai", "ai autocomplete"
        ]

    def kiem_tra_mang_va_ai_chrome(self, duong_dan_manifest):
        """Phân tích manifest.json của Chrome để tìm dấu hiệu dùng mạng hoặc AI."""
        if not os.path.exists(duong_dan_manifest):
            return False, "Không tìm thấy manifest"

        try:
            with open(duong_dan_manifest, "r", encoding="utf-8", errors="ignore") as f:
                du_lieu = json.load(f)

            ten = str(du_lieu.get("name", "")).lower()
            mo_ta = str(du_lieu.get("description", "")).lower()

            # 1. Kiểm tra từ khóa AI trong tên hoặc mô tả
            for tu in self.tu_khoa_ai:
                if tu in ten or tu in mo_ta:
                    return True, f"Tích hợp AI ({tu})"

            # 2. Kiểm tra quyền truy cập mạng (Network permissions)
            quyen_han = du_lieu.get("permissions", [])
            quyen_host = du_lieu.get("host_permissions", [])
            quyen_tong = [str(p).lower() for p in (quyen_han + quyen_host)]

            cac_quyen_nguy_hiem = [
                "webrequest", "webrequestblocking", "declarativenetrequest",
                "<all_urls>", "http://*/*", "https://*/*"
            ]

            for quyen in cac_quyen_nguy_hiem:
                if quyen in quyen_tong:
                    return True, f"Quyền truy cập mạng ({quyen})"

            # Kiểm tra URL cụ thể trong host_permissions
            for p in quyen_tong:
                if p.startswith("http://") or p.startswith("https://") or p.startswith("*://"):
                    return True, f"Kết nối máy chủ ngoài ({p})"

            return False, "Chỉ chạy offline / An toàn"

        except Exception as e:
            return False, f"Lỗi phân tích: {str(e)}"

    def kiem_tra_mang_va_ai_vscode(self, duong_dan_package):
        """Phân tích package.json của VS Code để nhận diện Extension AI hoặc gọi API ngoài."""
        if not os.path.exists(duong_dan_package):
            return False, "Không tìm thấy package.json"

        try:
            with open(duong_dan_package, "r", encoding="utf-8", errors="ignore") as f:
                du_lieu = json.load(f)

            ten = str(du_lieu.get("name", "")).lower()
            ten_hien_thi = str(du_lieu.get("displayName", "")).lower()
            mo_ta = str(du_lieu.get("description", "")).lower()
            tu_khoa = [str(k).lower() for k in du_lieu.get("keywords", [])]

            chuoi_nhan_dien = f"{ten} {ten_hien_thi} {mo_ta} {' '.join(tu_khoa)}"

            # 1. Nhận diện dấu vết AI qua từ khóa và metadata
            for tu in self.tu_khoa_ai:
                if tu in chuoi_nhan_dien:
                    return True, f"Công cụ lập trình AI ({tu})"

            # 2. Nhận diện API Language Model của VS Code (VS Code Copilot / Chat API)
            contributes = du_lieu.get("contributes", {})
            cac_muc_ai_vscode = ["chatParticipants", "languageModelTools", "interactiveSession"]
            for muc in cac_muc_ai_vscode:
                if muc in contributes:
                    return True, f"Sử dụng VS Code AI API ({muc})"

            # 3. Kiểm tra extension phụ thuộc (nếu kế thừa từ GitHub Copilot)
            phu_thuoc = du_lieu.get("extensionDependencies", [])
            for dep in phu_thuoc:
                if "copilot" in str(dep).lower():
                    return True, f"Phụ thuộc module Copilot ({dep})"

            return False, "Tiện ích cục bộ / An toàn"

        except Exception as e:
            return False, f"Lỗi phân tích: {str(e)}"

    def quet_chrome(self):
        """Quét Chrome và lọc extension có nguy cơ mạng/AI."""
        danh_sach = []
        duong_dan_user_data = os.path.join(self.duong_dan_appdata, r"Google\Chrome\User Data")
        if not os.path.exists(duong_dan_user_data):
            return danh_sach

        danh_sach_profile = ["Default"]
        try:
            for muc in os.listdir(duong_dan_user_data):
                if muc.startswith("Profile ") and os.path.isdir(os.path.join(duong_dan_user_data, muc)):
                    danh_sach_profile.append(muc)
        except Exception:
            pass

        for profile in danh_sach_profile:
            thu_muc_ext = os.path.join(duong_dan_user_data, profile, "Extensions")
            if not os.path.exists(thu_muc_ext):
                continue

            for ext_id in os.listdir(thu_muc_ext):
                duong_dan_id = os.path.join(thu_muc_ext, ext_id)
                if not os.path.isdir(duong_dan_id):
                    continue

                cac_phien_ban = [d for d in os.listdir(duong_dan_id) if os.path.isdir(os.path.join(duong_dan_id, d))]
                if not cac_phien_ban:
                    continue

                phien_ban = cac_phien_ban[-1]
                duong_dan_manifest = os.path.join(duong_dan_id, phien_ban, "manifest.json")

                ten_ext = ext_id
                if os.path.exists(duong_dan_manifest):
                    try:
                        with open(duong_dan_manifest, "r", encoding="utf-8", errors="ignore") as f:
                            du_lieu = json.load(f)
                            ten_goc = du_lieu.get("name", ext_id)
                            ten_ext = ten_goc if not ten_goc.startswith("__MSG_") else f"{ten_goc} ({ext_id})"
                    except Exception:
                        pass

                co_nguy_co, ly_do = self.kiem_tra_mang_va_ai_chrome(duong_dan_manifest)
                trang_thai = "TRÁI PHÉP" if co_nguy_co else "HỢP LỆ"

                danh_sach.append({
                    "loai": "Google Chrome",
                    "id": ext_id,
                    "ten": ten_ext,
                    "phien_ban": phien_ban,
                    "trang_thai": trang_thai,
                    "ly_do": ly_do,
                    "duong_dan": duong_dan_id,
                    "profile": profile
                })
        return danh_sach

    def quet_vscode(self):
        """Quét VS Code và lọc extension có nguy cơ mạng/AI."""
        danh_sach = []
        duong_dan_exts = os.path.join(self.duong_dan_userprofile, ".vscode", "extensions")
        if not os.path.exists(duong_dan_exts):
            return danh_sach

        for thu_muc in os.listdir(duong_dan_exts):
            duong_dan_ext = os.path.join(duong_dan_exts, thu_muc)
            if not os.path.isdir(duong_dan_ext):
                continue

            duong_dan_pkg = os.path.join(duong_dan_ext, "package.json")
            id_ext = thu_muc
            ten_ext = thu_muc
            phien_ban = "N/A"

            if os.path.exists(duong_dan_pkg):
                try:
                    with open(duong_dan_pkg, "r", encoding="utf-8", errors="ignore") as f:
                        du_lieu = json.load(f)
                        ten_goi = du_lieu.get("name", "")
                        nha_phat_trien = du_lieu.get("publisher", "")
                        if nha_phat_trien and ten_goi:
                            id_ext = f"{nha_phat_trien}.{ten_goi}"
                        ten_ext = du_lieu.get("displayName", du_lieu.get("name", thu_muc))
                        phien_ban = du_lieu.get("version", "N/A")
                except Exception:
                    pass

            co_nguy_co, ly_do = self.kiem_tra_mang_va_ai_vscode(duong_dan_pkg)
            trang_thai = "TRÁI PHÉP" if co_nguy_co else "HỢP LỆ"

            danh_sach.append({
                "loai": "VS Code",
                "id": id_ext,
                "ten": ten_ext,
                "phien_ban": phien_ban,
                "trang_thai": trang_thai,
                "ly_do": ly_do,
                "duong_dan": duong_dan_ext,
                "profile": "Default"
            })
        return danh_sach

    def quet_toan_bo(self):
        return self.quet_chrome() + self.quet_vscode()