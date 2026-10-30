import os
import json
import socket
import getpass
import urllib.request
from datetime import datetime

CONG_BROADCAST = 5001

class BoBaoCaoForensic:
    def __init__(self):
        self.ten_may_tinh = socket.gethostname()
        self.ten_nguoi_dung = getpass.getuser()
        self.dia_chi_ip_may_chu = None # Sẽ tự động dò tìm

    def tu_dong_do_tim_may_chu(self, thoi_gian_cho=2):
        """Lắng nghe tín hiệu Broadcast từ máy giáo viên trên mạng LAN."""
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.settimeout(thoi_gian_cho)
        try:
            s.bind(('', CONG_BROADCAST))
            du_lieu, dia_chi = s.recvfrom(1024)
            thong_diep = du_lieu.decode('utf-8')
            if thong_diep.startswith("EXAM_SERVER_BEACON:"):
                phan_tich = thong_diep.split(":")
                self.dia_chi_ip_may_chu = phan_tich[1]
                s.close()
                return self.dia_chi_ip_may_chu
        except Exception:
            pass
        s.close()
        return None

    def tao_du_lieu_forensic(self, danh_sach_ket_qua, thong_tin_ai=None):
        so_muc_chua_duyet = sum(1 for item in danh_sach_ket_qua if item.get("trang_thai") == "CHƯA ĐƯỢC PHÊ DUYỆT")
        so_muc_khong_xac_dinh = sum(1 for item in danh_sach_ket_qua if item.get("trang_thai") == "KHÔNG XÁC ĐỊNH")
        thoi_gian_hien_tai = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        du_lieu = {
            "thong_tin_he_thong": {
                "ten_may_tinh": self.ten_may_tinh,
                "tai_khoan_nguoi_dung": self.ten_nguoi_dung,
                "thoi_gian_kiem_tra": thoi_gian_hien_tai
            },
            "thong_ke": {
                "tong_so_extension": len(danh_sach_ket_qua),
                "duoc_phep": sum(1 for item in danh_sach_ket_qua if item.get("trang_thai") == "ĐƯỢC PHÉP"),
                "chua_duoc_phe_duyet": so_muc_chua_duyet,
                "khong_xac_dinh": so_muc_khong_xac_dinh,
                "ket_luan": "CẦN GIÁM THỊ RÀ SOÁT" if so_muc_chua_duyet or so_muc_khong_xac_dinh or thong_tin_ai else "ĐÃ ĐỐI CHIẾU ALLOWLIST"
            },
            "canh_bao_ai": bool(thong_tin_ai),
            "thong_tin_ai": thong_tin_ai,
            "danh_sach_chi_tiet": danh_sach_ket_qua
        }
        return du_lieu

    def gui_ve_server(self, du_lieu, ip_may_chu=None, cong=5000):
        target_ip = ip_may_chu or self.dia_chi_ip_may_chu
        if not target_ip:
            # Nếu chưa có IP thì tự quét mạng tìm máy chủ
            target_ip = self.tu_dong_do_tim_may_chu()

        if not target_ip:
            return False, "Không tìm thấy máy chủ giám thị trong mạng"

        url = f"http://{target_ip}:{cong}/"
        try:
            du_lieu_bytes = json.dumps(du_lieu).encode('utf-8')
            yeu_cau = urllib.request.Request(url, data=du_lieu_bytes, headers={'Content-Type': 'application/json'})
            with urllib.request.urlopen(yeu_cau, timeout=3) as phan_hoi:
                return phan_hoi.status == 200, None
        except Exception as e:
            return False, str(e)

    def xuat_file_json(self, danh_sach_ket_qua, duong_dan_luu):
        du_lieu = self.tao_du_lieu_forensic(danh_sach_ket_qua)
        try:
            with open(duong_dan_luu, "w", encoding="utf-8") as f:
                json.dump(du_lieu, f, ensure_ascii=False, indent=4)
            return True, None
        except Exception as e:
            return False, str(e)
