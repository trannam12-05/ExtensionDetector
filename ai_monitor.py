import os
import time
import threading
import ctypes
import unicodedata
from datetime import datetime

class GiamSatThiSinhThoiGianThuc:
    def __init__(self, callback_bat_dau_thi=None, callback_vi_pham=None):
        self.dang_chay = False
        self.luong_giam_sat = None
        self.callback_bat_dau_thi = callback_bat_dau_thi
        self.callback_vi_pham = callback_vi_pham

        self.da_vao_web_thi = False
        self.thoi_gian_bat_dau = None

        # Danh mục trang web thi hợp lệ
        self.danh_sach_web_thi = [
            "code.ptit", "code.ptit.edu.vn", "code ptit",
            "db.ptit", "db ptit", "ptit.edu.vn",
            "vnoi", "spoj", "codeptit"
        ]

        # Danh mục công cụ AI
        self.danh_sach_ai = [
            "chatgpt", "openai", "claude", "gemini", "deepseek", 
            "copilot", "cursor", "blackbox", "codeium", "tabnine",
            "poe.com", "perplexity", "qwen", "phind"
        ]

        self.danh_sach_trinh_duyet = [
            "google chrome", "microsoft edge", "firefox", "cốc cốc", "brave", "opera"
        ]

    def chuan_hoa_chuoi(self, chuoi):
        chuoi = chuoi.lower()
        chuoi = unicodedata.normalize("NFD", chuoi)
        chuoi = "".join(ch for ch in chuoi if unicodedata.category(ch) != "Mn")
        return "".join(ch for ch in chuoi if ch.isalnum())

    def da_chua_web_thi(self, chuoi):
        chuoi_chuan = self.chuan_hoa_chuoi(chuoi)
        for trang in self.danh_sach_web_thi:
            if self.chuan_hoa_chuoi(trang) in chuoi_chuan:
                return True
        return False

    def lay_tieu_de_cua_so_active(self):
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            do_dai = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            if do_dai > 0:
                dem = ctypes.create_unicode_buffer(do_dai + 1)
                ctypes.windll.user32.GetWindowTextW(hwnd, dem, do_dai + 1)
                return dem.value
        return ""

    def xu_ly_giam_sat(self):
        tieu_de = self.lay_tieu_de_cua_so_active()
        if not tieu_de:
            return

        chuoi = tieu_de.lower()
        chuoi_chuan = self.chuan_hoa_chuoi(chuoi)
        la_trinh_duyet = any(b in chuoi for b in self.danh_sach_trinh_duyet)

        # 1. KÍCH HOẠT CA THI KHI HỌC SINH MỞ ĐÚNG TRANG THI
        if not self.da_vao_web_thi:
            if la_trinh_duyet and self.da_chua_web_thi(chuoi):
                self.da_vao_web_thi = True
                self.thoi_gian_bat_dau = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if self.callback_bat_dau_thi:
                    self.callback_bat_dau_thi(self.thoi_gian_bat_dau, tieu_de)
            return

        # 2. KHI ĐÃ BẮT ĐẦU CA THI: KIỂM SOÁT HÀNH VI
        thoi_diem_hien_tai = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Vi phạm 1: Dùng AI (bất kể qua trình duyệt hay phần mềm độc lập)
        for ai in self.danh_sach_ai:
            if ai in chuoi:
                if self.callback_vi_pham:
                    self.callback_vi_pham("Sử dụng công cụ AI", f"Cửa sổ: '{tieu_de}'", thoi_diem_hien_tai)
                return

        # Vi phạm 2: Đang dùng trình duyệt nhưng vào trang ngoài danh mục thi
        if la_trinh_duyet:
            # Cho phép tab mới trống hoặc các trang web thi
            la_hop_le = self.da_chua_web_thi(chuoi) or any(t in chuoi_chuan for t in ["newtab", "aboutblank", "tabmoi"])
            if not la_hop_le:
                if self.callback_vi_pham:
                    self.callback_vi_pham("Truy cập web ngoài phạm vi", f"Cửa sổ: '{tieu_de}'", thoi_diem_hien_tai)
                return

    def vong_lap(self):
        while self.dang_chay:
            self.xu_ly_giam_sat()
            time.sleep(2)

    def bat_dau(self):
        if not self.dang_chay:
            self.dang_chay = True
            self.luong_giam_sat = threading.Thread(target=self.vong_lap, daemon=True)
            self.luong_giam_sat.start()

    def dung_lai(self):
        self.dang_chay = False