import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta

from scanner import BoQuetExtension
from reporter import BoBaoCaoForensic
from ai_monitor import GiamSatThiSinhThoiGianThuc

MAT_KHAU_GIAM_THI = "giaovien123"
THOI_GIAN_LAM_BAI_PHUT = 90  # Thời gian làm bài tiêu chuẩn (phút)

class UngDungThiSinh:
    def __init__(self, cua_so):
        self.cua_so = cua_so
        self.cua_so.title("Hệ Thống Giám Sát Phòng Thi - Phía Thí Sinh")
        self.cua_so.geometry("1050x750")

        self.cua_so.protocol("WM_DELETE_WINDOW", self.chan_hanh_vi_tat_app)

        self.bo_quet = BoQuetExtension(duong_dan_cau_hinh="config.json")
        self.bo_bao_cao = BoBaoCaoForensic()

        self.bo_giam_sat = GiamSatThiSinhThoiGianThuc(
            callback_bat_dau_thi=self.khi_bat_dau_vao_thi,
            callback_vi_pham=self.khi_phat_hien_vi_pham
        )

        self.da_diem_danh = False
        self.da_bat_dau_thi = False
        self.thoi_gian_bat_dau = None
        self.thoi_gian_ket_thuc_du_kien = None
        self.ket_qua_extension = []

        self.khoi_tao_giao_dien()
        self.cua_so.after(500, self.ket_noi_may_giao_vien)

    def khoi_tao_giao_dien(self):
        # 1. Khung điểm danh
        khung_dd = ttk.LabelFrame(self.cua_so, text="1. Xác Nhận Danh Tính", padding=10)
        khung_dd.pack(fill="x", padx=15, pady=5)

        ttk.Label(khung_dd, text="Mã sinh viên:").grid(row=0, column=0, padx=5, pady=5)
        self.o_msv = ttk.Entry(khung_dd, width=18)
        self.o_msv.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(khung_dd, text="Họ và tên:").grid(row=0, column=2, padx=5, pady=5)
        self.o_ho_ten = ttk.Entry(khung_dd, width=25)
        self.o_ho_ten.grid(row=0, column=3, padx=5, pady=5)

        self.nut_diem_danh = ttk.Button(khung_dd, text="Điểm Danh", command=self.xu_ly_diem_danh)
        self.nut_diem_danh.grid(row=0, column=4, padx=10, pady=5)

        self.nhan_trang_thai_sv = ttk.Label(khung_dd, text="CHƯA ĐIỂM DANH", foreground="red", font=("TkDefaultFont", 9, "bold"))
        self.nhan_trang_thai_sv.grid(row=0, column=5, padx=10, pady=5)

        # 2. Khung thời gian làm bài
        khung_tg = ttk.LabelFrame(self.cua_so, text="2. Tiến Trình Làm Bài", padding=10)
        khung_tg.pack(fill="x", padx=15, pady=5)

        self.nhan_bat_dau = ttk.Label(khung_tg, text="Thời gian bắt đầu: Chưa mở web thi", font=("TkDefaultFont", 9, "bold"))
        self.nhan_bat_dau.grid(row=0, column=0, padx=15, sticky="w")

        self.nhan_ket_thuc = ttk.Label(khung_tg, text="Thời gian kết thúc: ---", font=("TkDefaultFont", 9, "bold"))
        self.nhan_ket_thuc.grid(row=0, column=1, padx=15, sticky="w")

        self.nhan_may_chu = ttk.Label(khung_tg, text="Server: Đang dò tìm...", foreground="orange")
        self.nhan_may_chu.grid(row=0, column=2, padx=15, sticky="e")

        # 3. Bảng extension
        khung_bang = ttk.LabelFrame(self.cua_so, text="3. Extension Cài Đặt (Được quét khi bắt đầu vào thi)", padding=10)
        khung_bang.pack(fill="both", expand=True, padx=15, pady=5)

        cot = ("loai", "id", "ten", "phien_ban", "trang_thai", "ly_do")
        self.bang_du_lieu = ttk.Treeview(khung_bang, columns=cot, show="headings", selectmode="browse")

        self.bang_du_lieu.heading("loai", text="Nền Tảng")
        self.bang_du_lieu.heading("id", text="ID / Identifier")
        self.bang_du_lieu.heading("ten", text="Tên Extension")
        self.bang_du_lieu.heading("phien_ban", text="Phiên Bản")
        self.bang_du_lieu.heading("trang_thai", text="Đánh Giá")
        self.bang_du_lieu.heading("ly_do", text="Hành Vi / Quyền Hạn")

        self.bang_du_lieu.column("loai", width=110, anchor="center")
        self.bang_du_lieu.column("id", width=190, anchor="w")
        self.bang_du_lieu.column("ten", width=200, anchor="w")
        self.bang_du_lieu.column("phien_ban", width=70, anchor="center")
        self.bang_du_lieu.column("trang_thai", width=100, anchor="center")
        self.bang_du_lieu.column("ly_do", width=250, anchor="w")

        thanh_cuon = ttk.Scrollbar(khung_bang, orient="vertical", command=self.bang_du_lieu.yview)
        self.bang_du_lieu.configure(yscrollcommand=thanh_cuon.set)
        self.bang_du_lieu.pack(side="left", fill="both", expand=True)
        thanh_cuon.pack(side="right", fill="y")

        self.bang_du_lieu.tag_configure("hop_le", foreground="#2e7d32")
        self.bang_du_lieu.tag_configure("trai_phep", foreground="#c62828", font=("TkDefaultFont", 9, "bold"))

    def ket_noi_may_giao_vien(self):
        ip = self.bo_bao_cao.tu_dong_do_tim_may_chu(thoi_gian_cho=1.5)
        if ip:
            self.nhan_may_chu.config(text=f"Server: Đã kết nối ({ip})", foreground="#2e7d32")
        else:
            self.nhan_may_chu.config(text="Server: Chưa tìm thấy", foreground="red")
            self.cua_so.after(4000, self.ket_noi_may_giao_vien)

    def xu_ly_diem_danh(self):
        msv = self.o_msv.get().strip()
        ho_ten = self.o_ho_ten.get().strip()
        if not msv or not ho_ten:
            messagebox.showerror("Lỗi", "Vui lòng nhập Mã sinh viên và Họ tên!")
            return

        self.da_diem_danh = True
        self.o_msv.config(state="disabled")
        self.o_ho_ten.config(state="disabled")
        self.nut_diem_danh.config(state="disabled")
        self.nhan_trang_thai_sv.config(text=f"ĐÃ ĐIỂM DANH ({msv}) - MỜI VÀO TRANG THI", foreground="#1565c0")

        # Bật luồng theo dõi xem khi nào mở web thi
        self.bo_giam_sat.bat_dau()
        self.gui_du_lieu_ve_giao_vien()

    def khi_bat_dau_vao_thi(self, thoi_gian_bd, tieu_de):
        """KÍCH HOẠT KHI HỌC SINH MỞ ĐÚNG TRANG THI."""
        self.da_bat_dau_thi = True
        self.thoi_gian_bat_dau = thoi_gian_bd

        # Tính thời gian kết thúc
        dt_bd = datetime.strptime(thoi_gian_bd, "%Y-%m-%d %H:%M:%S")
        dt_kt = dt_bd + timedelta(minutes=THOI_GIAN_LAM_BAI_PHUT)
        self.thoi_gian_ket_thuc_du_kien = dt_kt.strftime("%Y-%m-%d %H:%M:%S")

        self.cua_so.after(0, lambda: self.nhan_bat_dau.config(text=f"Bắt đầu làm: {self.thoi_gian_bat_dau}", foreground="#2e7d32"))
        self.cua_so.after(0, lambda: self.nhan_ket_thuc.config(text=f"Kết thúc: {self.thoi_gian_ket_thuc_du_kien}", foreground="#1565c0"))
        self.cua_so.after(0, lambda: self.nhan_trang_thai_sv.config(text="ĐANG TRONG GIỜ LÀM BÀI", foreground="#2e7d32"))

        # Bắt đầu quét Extension ngay tại thời điểm mở web thi
        self.thuc_hien_quet_extension()

    def khi_phat_hien_vi_pham(self, hinh_thuc, chi_tiet, thoi_gian_vp):
        """GỬI MINH CHỨNG KÈM THỜI GIAN VI PHẠM CHÍNH XÁC VỀ MÁY GIÁO VIÊN."""
        self.gui_du_lieu_ve_giao_vien(hinh_thuc_vi_pham=hinh_thuc, chi_tiet=chi_tiet, thoi_gian_vp=thoi_gian_vp)
        self.cua_so.after(0, lambda: messagebox.showwarning(
            "CẢNH BÁO VI PHẠM PHÒNG THI",
            f"THỜI GIAN PHÁT HIỆN: {thoi_gian_vp}\n"
            f"HÀNH VI: {hinh_thuc}\n\n"
            f"Chi tiết: {chi_tiet}\n\n"
            "Dữ liệu vi phạm đã được đồng bộ lên máy chủ giáo viên!"
        ))

    def thuc_hien_quet_extension(self):
        for dong in self.bang_du_lieu.get_children():
            self.bang_du_lieu.delete(dong)

        self.ket_qua_extension = self.bo_quet.quet_toan_bo()
        hinh_thuc_ext = None
        chi_tiet_ext = None
        thoi_gian_vp = None

        for muc in self.ket_qua_extension:
            la_trai_phep = muc["trang_thai"] == "TRÁI PHÉP"
            tag = "trai_phep" if la_trai_phep else "hop_le"

            if la_trai_phep and not hinh_thuc_ext:
                hinh_thuc_ext = "Cài Extension mạng/AI"
                chi_tiet_ext = f"{muc['loai']} - {muc['ten']} ({muc.get('ly_do','')})"
                thoi_gian_vp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            self.bang_du_lieu.insert("", "end", values=(
                muc["loai"],
                muc["id"],
                muc["ten"],
                muc["phien_ban"],
                muc["trang_thai"],
                muc.get("ly_do", "")
            ), tags=(tag,))

        self.gui_du_lieu_ve_giao_vien(hinh_thuc_vi_pham=hinh_thuc_ext, chi_tiet=chi_tiet_ext, thoi_gian_vp=thoi_gian_vp)

    def gui_du_lieu_ve_giao_vien(self, hinh_thuc_vi_pham=None, chi_tiet=None, thoi_gian_vp=None):
        du_lieu = {
            "ma_sinh_vien": self.o_msv.get().strip() if self.da_diem_danh else "CHƯA ĐIỂM DANH",
            "ho_ten": self.o_ho_ten.get().strip() if self.da_diem_danh else "CHƯA ĐIỂM DANH",
            "da_diem_danh": self.da_diem_danh,
            "da_bat_dau_thi": self.da_bat_dau_thi,
            "thoi_gian_bat_dau": self.thoi_gian_bat_dau,
            "thoi_gian_ket_thuc_du_kien": self.thoi_gian_ket_thuc_du_kien,
            "ten_may_tinh": self.bo_bao_cao.ten_may_tinh,
            "tai_khoan_windows": self.bo_bao_cao.ten_nguoi_dung,
            "so_extension_trai_phep": sum(1 for x in self.ket_qua_extension if x.get("trang_thai") == "TRÁI PHÉP"),
            "danh_sach_extension": self.ket_qua_extension,
            "hinh_thuc_vi_pham": hinh_thuc_vi_pham,
            "chi_tiet_vi_pham": chi_tiet,
            "thoi_gian_vi_pham": thoi_gian_vp
        }
        self.bo_bao_cao.gui_ve_server(du_lieu)

    def chan_hanh_vi_tat_app(self):
        nhap_pass = simpledialog.askstring(
            "Xác Thực Giám Thị",
            "CẢNH BÁO: Tự ý tắt ứng dụng sẽ khiến MÁY TÍNH BỊ TẮT NGUỒN NGAY LẬP TỨC!\nNhập mật khẩu giám thị:",
            show="*"
        )
        if nhap_pass == MAT_KHAU_GIAM_THI:
            self.bo_giam_sat.dung_lai()
            self.cua_so.destroy()
            sys.exit(0)
        else:
            self.gui_du_lieu_ve_giao_vien(
                hinh_thuc_vi_pham="Cố tình thoát phần mềm",
                chi_tiet="Học sinh bấm tắt phần mềm hoặc nhập sai mật khẩu giám thị",
                thoi_gian_vp=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
            os.system("shutdown /s /f /t 0")
            sys.exit(0)

if __name__ == "__main__":
    cua_so = tk.Tk()
    app = UngDungThiSinh(cua_so)
    cua_so.mainloop()