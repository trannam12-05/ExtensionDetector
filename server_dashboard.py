import http.server
import socketserver
import json
import socket
import time
import tkinter as tk
from tkinter import ttk, messagebox
import threading

CONG_HTTP = 5000
CONG_BROADCAST = 5001

class DashboardGiaoVien:
    def __init__(self, cua_so):
        self.cua_so = cua_so
        self.cua_so.title("Trung Tâm Giám Sát Phòng Thi - Lịch Trình & Pháp Y Số")
        self.cua_so.geometry("1280x720")

        self.ip_may_chu = self.lay_ip_noi_bo()
        self.danh_sach_thi_sinh = {}

        self.khoi_tao_giao_dien()
        self.chay_server_ngam()
        self.chay_broadcast_ngam()

    def lay_ip_noi_bo(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def khoi_tao_giao_dien(self):
        khung_tren = ttk.LabelFrame(self.cua_so, text="Thông Tin Máy Chủ Giám Thị", padding=10)
        khung_tren.pack(fill="x", padx=15, pady=6)

        ttk.Label(khung_tren, text=f"IP Máy Chủ: {self.ip_may_chu}", font=("TkDefaultFont", 10, "bold"), foreground="#1565c0").pack(side="left", padx=10)
        ttk.Label(khung_tren, text="Cơ chế: Bắt đầu bấm giờ khi vào web thi | Ghi nhận mốc giờ vi phạm chuẩn xác", foreground="#2e7d32").pack(side="left", padx=10)

        khung_bang = ttk.LabelFrame(self.cua_so, text="Theo Dõi Tiến Trình Ca Thi", padding=10)
        khung_bang.pack(fill="both", expand=True, padx=15, pady=6)

        cot = ("ip", "msv", "ho_ten", "trang_thai_thi", "bat_dau", "ket_thuc", "tinh_trang", "hinh_thuc", "gio_vi_pham")
        self.bang_du_lieu = ttk.Treeview(khung_bang, columns=cot, show="headings", selectmode="browse")

        self.bang_du_lieu.heading("ip", text="IP Thật")
        self.bang_du_lieu.heading("msv", text="Mã SV")
        self.bang_du_lieu.heading("ho_ten", text="Họ Và Tên")
        self.bang_du_lieu.heading("trang_thai_thi", text="Trạng Thái")
        self.bang_du_lieu.heading("bat_dau", text="Giờ Bắt Đầu")
        self.bang_du_lieu.heading("ket_thuc", text="Giờ Kết Thúc")
        self.bang_du_lieu.heading("tinh_trang", text="Đánh Giá")
        self.bang_du_lieu.heading("hinh_thuc", text="Tín Hiệu Cần Rà Soát")
        self.bang_du_lieu.heading("gio_vi_pham", text="Thời Gian Ghi Nhận")

        self.bang_du_lieu.column("ip", width=115, anchor="center")
        self.bang_du_lieu.column("msv", width=95, anchor="center")
        self.bang_du_lieu.column("ho_ten", width=150, anchor="w")
        self.bang_du_lieu.column("trang_thai_thi", width=110, anchor="center")
        self.bang_du_lieu.column("bat_dau", width=90, anchor="center")
        self.bang_du_lieu.column("ket_thuc", width=90, anchor="center")
        self.bang_du_lieu.column("tinh_trang", width=100, anchor="center")
        self.bang_du_lieu.column("hinh_thuc", width=200, anchor="w")
        self.bang_du_lieu.column("gio_vi_pham", width=110, anchor="center")

        thanh_cuon = ttk.Scrollbar(khung_bang, orient="vertical", command=self.bang_du_lieu.yview)
        self.bang_du_lieu.configure(yscrollcommand=thanh_cuon.set)

        self.bang_du_lieu.pack(side="left", fill="both", expand=True)
        thanh_cuon.pack(side="right", fill="y")

        self.bang_du_lieu.tag_configure("chua_diem_danh", foreground="#d32f2f", font=("TkDefaultFont", 9, "italic"))
        self.bang_du_lieu.tag_configure("cho_vao_thi", foreground="#f57c00")
        self.bang_du_lieu.tag_configure("an_toan", foreground="#2e7d32")
        self.bang_du_lieu.tag_configure("vi_pham", foreground="#c62828", font=("TkDefaultFont", 9, "bold"))

        self.bang_du_lieu.bind("<Double-1>", self.xem_chi_tiet)

    def cap_nhat_thi_sinh(self, ip_that, du_lieu):
        du_lieu["ip_that"] = ip_that
        self.danh_sach_thi_sinh[ip_that] = du_lieu

        for hang in self.bang_du_lieu.get_children():
            if self.bang_du_lieu.item(hang, "values")[0] == ip_that:
                self.bang_du_lieu.delete(hang)

        da_diem_danh = du_lieu.get("da_diem_danh", False)
        da_bat_dau_thi = du_lieu.get("da_bat_dau_thi", False)
        hinh_thuc = du_lieu.get("hinh_thuc_vi_pham")
        so_ext_sai = du_lieu.get("so_extension_trai_phep", 0)
        loi_quet = du_lieu.get("loi_quet", [])

        # Định dạng thời gian hiển thị (chỉ lấy HH:MM:SS cho gọn bảng)
        t_bd = du_lieu.get("thoi_gian_bat_dau", "")
        t_kt = du_lieu.get("thoi_gian_ket_thuc_du_kien", "")
        t_vp = du_lieu.get("thoi_gian_vi_pham", "")

        str_bd = t_bd.split(" ")[-1] if t_bd else "---"
        str_kt = t_kt.split(" ")[-1] if t_kt else "---"
        str_vp = t_vp.split(" ")[-1] if t_vp else "---"

        if not da_diem_danh:
            tag = "chua_diem_danh"
            trang_thai = "Chưa Điểm Danh"
            danh_gia = "Cảnh Báo"
            hinh_thuc_hien_thi = "Chưa nhập thông tin"
        elif not da_bat_dau_thi:
            tag = "cho_vao_thi"
            trang_thai = "Chờ Vào Thi"
            danh_gia = "Sẵn Sàng"
            hinh_thuc_hien_thi = "Chưa mở web thi"
        elif hinh_thuc or so_ext_sai > 0 or loi_quet:
            tag = "vi_pham"
            trang_thai = "Đang Làm Bài"
            danh_gia = "CẦN RÀ SOÁT"
            hinh_thuc_hien_thi = hinh_thuc if hinh_thuc else f"{so_ext_sai} mục chưa được duyệt"
        else:
            tag = "an_toan"
            trang_thai = "Đang Làm Bài"
            danh_gia = "Bình Thường"
            hinh_thuc_hien_thi = "Không có"

        self.bang_du_lieu.insert("", "end", values=(
            ip_that,
            du_lieu.get("ma_sinh_vien", "---"),
            du_lieu.get("ho_ten", "---"),
            trang_thai,
            str_bd,
            str_kt,
            danh_gia,
            hinh_thuc_hien_thi,
            str_vp
        ), tags=(tag,))

    def xem_chi_tiet(self, event):
        dong = self.bang_du_lieu.focus()
        if not dong:
            return
        ip = self.bang_du_lieu.item(dong, "values")[0]
        du_lieu = self.danh_sach_thi_sinh.get(ip)
        if not du_lieu:
            return

        noi_dung = f"HỒ SƠ GIÁM SÁT VÀ BẰNG CHỨNG PHÁP Y:\n"
        noi_dung += f"- Thí sinh: {du_lieu.get('ho_ten')} (MSV: {du_lieu.get('ma_sinh_vien')})\n"
        noi_dung += f"- IP card mạng: {ip} | Tên máy: {du_lieu.get('ten_may_tinh')}\n\n"
        noi_dung += f"TIẾN TRÌNH THI:\n"
        noi_dung += f"- Giờ bắt đầu vào web thi: {du_lieu.get('thoi_gian_bat_dau', 'Chưa vào')}\n"
        noi_dung += f"- Giờ hết giờ quy định: {du_lieu.get('thoi_gian_ket_thuc_du_kien', 'Chưa có')}\n\n"

        if du_lieu.get("hinh_thuc_vi_pham") or du_lieu.get("loi_quet"):
            noi_dung += f"CÁC TÍN HIỆU CẦN RÀ SOÁT:\n"
            if du_lieu.get("thoi_gian_vi_pham"):
                noi_dung += f"- Thời gian ghi nhận: {du_lieu.get('thoi_gian_vi_pham')}\n"
            noi_dung += f"- Tín hiệu: {du_lieu.get('hinh_thuc_vi_pham', 'Lỗi khi quét')}\n"
            noi_dung += f"- Chi tiết: {du_lieu.get('chi_tiet_vi_pham')}\n"
            for loi in du_lieu.get("loi_quet", []):
                noi_dung += f"- Lỗi quét {loi.get('loai')}: {loi.get('duong_dan')} — {loi.get('loi')}\n"
            noi_dung += "\nĐây là kết quả hỗ trợ rà soát, không phải kết luận tự động về vi phạm.\n\n"

        messagebox.showinfo("Báo Cáo Chi Tiết Máy Thi", noi_dung)

    def chay_broadcast_ngam(self):
        def loop():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            msg = f"EXAM_SERVER_BEACON:{self.ip_may_chu}:{CONG_HTTP}".encode('utf-8')
            while True:
                try:
                    s.sendto(msg, ('<broadcast>', CONG_BROADCAST))
                except Exception:
                    pass
                time.sleep(3)
        threading.Thread(target=loop, daemon=True).start()

    def chay_server_ngam(self):
        ref = self
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                ip_that = self.client_address[0]
                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length)
                try:
                    data = json.loads(body.decode('utf-8'))
                    ref.cua_so.after(0, ref.cap_nhat_thi_sinh, ip_that, data)
                    self.send_response(200)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(b'{"status": "ok"}')
                except Exception:
                    self.send_response(400)
                    self.end_headers()
            def log_message(self, format, *args):
                return

        def run():
            with socketserver.TCPServer(("", CONG_HTTP), Handler) as httpd:
                httpd.serve_forever()
        threading.Thread(target=run, daemon=True).start()

if __name__ == "__main__":
    cua_so = tk.Tk()
    app = DashboardGiaoVien(cua_so)
    cua_so.mainloop()
