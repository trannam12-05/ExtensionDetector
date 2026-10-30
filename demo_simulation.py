"""Run an isolated, clearly labelled UI simulation using synthetic extensions."""
import ctypes
import json
import os
import struct
import sys
import threading
import time
import zlib
from pathlib import Path


BASE = Path(sys.base_prefix)
TCL = ctypes.WinDLL(str(BASE / "DLLs" / "tcl86t.dll"))
TCL.Tcl_FindExecutable.argtypes = [ctypes.c_wchar_p]
TCL.Tcl_FindExecutable(sys.executable)
TCL.Tcl_CreateInterp.restype = ctypes.c_void_p
_tcl_interp = TCL.Tcl_CreateInterp()
TCL.Tcl_SetVar.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
TCL.Tcl_SetVar.restype = ctypes.c_char_p
TCL.Tcl_SetVar(_tcl_interp, b"tcl_library", str(BASE / "tcl" / "tcl8.6").replace("\\", "/").encode(), 0)
TCL.Tcl_Init.argtypes = [ctypes.c_void_p]
TCL.Tcl_Init.restype = ctypes.c_int
if TCL.Tcl_Init(_tcl_interp) != 0:
    raise RuntimeError("Không khởi tạo được Tcl cho demo")

import tkinter as tk
from tkinter import ttk
from urllib.request import Request, urlopen

import main as student_module
import server_dashboard as dashboard_module
from reporter import BoBaoCaoForensic
from scanner import BoQuetExtension


ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "demo_artifacts"
FIXTURES = ARTIFACTS / "fixtures"
SCREENSHOTS = ARTIFACTS / "screenshots"
CONFIG = ARTIFACTS / "demo_config.json"
RESULTS = ARTIFACTS / "simulation_results.json"


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def prepare_fixtures():
    chrome = FIXTURES / "Chrome User Data" / "Default" / "Extensions"
    vscode = FIXTURES / "VS Code extensions"
    allowed_chrome = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
    unapproved_chrome = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
    _write_json(chrome / allowed_chrome / "1.0.0" / "manifest.json", {
        "manifest_version": 3,
        "name": "Demo Reference Helper",
        "version": "1.0.0",
        "description": "Synthetic allowlisted reference extension",
        "host_permissions": ["https://reference.example.test/*"],
    })
    _write_json(chrome / unapproved_chrome / "1.0.0" / "manifest.json", {
        "manifest_version": 3,
        "name": "Demo ChatGPT Assistant",
        "version": "1.0.0",
        "description": "Synthetic AI extension for the simulation only",
        "host_permissions": ["<all_urls>"],
        "permissions": ["storage"],
    })
    _write_json(vscode / "demo.allowed-helper-1.0.0" / "package.json", {
        "publisher": "demo",
        "name": "allowed-helper",
        "displayName": "Demo Allowed Helper",
        "version": "1.0.0",
        "description": "Synthetic allowlisted extension",
    })
    bad_pkg = vscode / "demo.broken-metadata-1.0.0" / "package.json"
    bad_pkg.parent.mkdir(parents=True, exist_ok=True)
    bad_pkg.write_text('{ "publisher": "demo", "name": ', encoding="utf-8")
    _write_json(CONFIG, {
        "chrome_whitelist": [allowed_chrome],
        "vscode_whitelist": ["demo.allowed-helper"],
        "chrome_user_data_dir": str(FIXTURES / "Chrome User Data"),
        "vscode_extensions_dir": str(vscode),
    })
    return allowed_chrome, unapproved_chrome


def _png_chunk(kind, data):
    body = kind + data
    return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def capture_window(hwnd, output):
    """Capture a real top-level Windows window to PNG using PrintWindow/GDI."""
    user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

    class Rect(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    class BitmapInfoHeader(ctypes.Structure):
        _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                    ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                    ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                    ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                    ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                    ("biClrImportant", ctypes.c_uint32)]

    class BitmapInfo(ctypes.Structure):
        _fields_ = [("bmiHeader", BitmapInfoHeader), ("bmiColors", ctypes.c_uint32 * 3)]

    rect = Rect()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise OSError("Không lấy được kích thước cửa sổ")
    width, height = rect.right - rect.left, rect.bottom - rect.top
    if width < 2 or height < 2:
        raise ValueError("Cửa sổ demo chưa hiển thị")
    window_dc = user32.GetWindowDC(hwnd)
    memory_dc = gdi32.CreateCompatibleDC(window_dc)
    bitmap = gdi32.CreateCompatibleBitmap(window_dc, width, height)
    old_bitmap = gdi32.SelectObject(memory_dc, bitmap)
    try:
        if not user32.PrintWindow(hwnd, memory_dc, 2):
            raise OSError("Windows PrintWindow không chụp được cửa sổ")
        info = BitmapInfo()
        info.bmiHeader = BitmapInfoHeader(ctypes.sizeof(BitmapInfoHeader), width, height, 1, 32, 0,
                                           width * height * 4, 0, 0, 0, 0)
        pixels = (ctypes.c_ubyte * (width * height * 4))()
        gdi32.GetDIBits(memory_dc, bitmap, 0, height, pixels, ctypes.byref(info), 0)
        raw = bytes(pixels)
    finally:
        gdi32.SelectObject(memory_dc, old_bitmap)
        gdi32.DeleteObject(bitmap)
        gdi32.DeleteDC(memory_dc)
        user32.ReleaseDC(hwnd, window_dc)
    rows = []
    for y in range(height - 1, -1, -1):
        row = raw[y * width * 4:(y + 1) * width * 4]
        rgba = bytearray(width * 4)
        for x in range(width):
            b, g, r, _a = row[x * 4:x * 4 + 4]
            rgba[x * 4:x * 4 + 4] = bytes((r, g, b, 255))
        rows.append(b"\x00" + rgba)
    png = b"\x89PNG\r\n\x1a\n"
    png += _png_chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 6, 0, 0, 0))
    png += _png_chunk(b"IDAT", zlib.compress(b"".join(rows), 6))
    png += _png_chunk(b"IEND", b"")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(png)
    return {"path": str(output), "width": width, "height": height}


def find_window(title):
    hwnd = ctypes.windll.user32.FindWindowW(None, title)
    return hwnd or 0


class DemoReporter(BoBaoCaoForensic):
    def tu_dong_do_tim_may_chu(self, thoi_gian_cho=2):
        self.dia_chi_ip_may_chu = "127.0.0.1"
        return self.dia_chi_ip_may_chu

    def gui_ve_server(self, du_lieu, ip_may_chu=None, cong=5000):
        try:
            body = json.dumps(du_lieu, ensure_ascii=False).encode("utf-8")
            request = Request(f"http://127.0.0.1:{cong}/", data=body,
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=2) as response:
                return response.status == 200, None
        except Exception as exc:
            return False, str(exc)


def main():
    allowed_chrome, unapproved_chrome = prepare_fixtures()
    student_module.BoQuetExtension = lambda duong_dan_cau_hinh="config.json": BoQuetExtension(str(CONFIG))
    student_module.BoBaoCaoForensic = DemoReporter
    dashboard_module.DashboardGiaoVien.lay_ip_noi_bo = lambda self: "127.0.0.1"

    dashboard_root = tk.Tk()
    dashboard = dashboard_module.DashboardGiaoVien(dashboard_root)
    student_root = tk.Toplevel(dashboard_root)
    app = student_module.UngDungThiSinh(student_root)
    student_root.title("Hệ Thống Giám Sát Phòng Thi - Phía Thí Sinh [MÔ PHỎNG]")
    student_root.geometry("1490x820+10+10")
    for column, width in (("loai", 125), ("id", 255), ("ten", 260),
                          ("phien_ban", 90), ("trang_thai", 175), ("ly_do", 480)):
        app.bang_du_lieu.column(column, width=width)
    app.nhan_trang_thai_sv.config(text="MÔ PHỎNG — CHƯA ĐIỂM DANH", foreground="#6a1b9a")
    app.bo_bao_cao.dia_chi_ip_may_chu = "127.0.0.1"

    sim_root = tk.Toplevel(dashboard_root)
    sim_root.title("Trình duyệt giả lập — MÔ PHỎNG")
    sim_root.geometry("420x120+80+80")
    sim_root.attributes("-topmost", True)
    sim_label = ttk.Label(sim_root, text="Cửa sổ trình duyệt giả lập\nKhông mở trang web thật", padding=18,
                          font=("TkDefaultFont", 11, "bold"))
    sim_label.pack(fill="both", expand=True)

    incident_lock = threading.Lock()
    incident_seen = {"value": False}
    incidents = []
    screenshots = []
    original_incident = app.bo_giam_sat.callback_vi_pham
    original_warning = student_module.messagebox.showwarning

    def one_shot_incident(kind, details, timestamp):
        with incident_lock:
            if incident_seen["value"]:
                return
            incident_seen["value"] = True
        app.bo_giam_sat.dung_lai()
        incidents.append({"loai": kind, "chi_tiet": details, "thoi_gian": timestamp,
                          "nguon": "Tiêu đề cửa sổ giả lập; không mở trang AI/web thật"})
        original_incident(kind, details, timestamp)

    app.bo_giam_sat.callback_vi_pham = one_shot_incident

    def close_modal(title):
        hwnd = find_window(title)
        if hwnd:
            ctypes.windll.user32.PostMessageW(hwnd, 0x0010, 0, 0)

    def demo_warning(title, message):
        student_root.after(250, lambda: original_warning(title, message))
        path = SCREENSHOTS / ("03_canh_bao_web_ngoai.png" if "Truy cập web ngoài phạm vi" in message else "02_canh_bao_ai.png")

        def save_modal():
            hwnd = find_window(title)
            if hwnd:
                screenshots.append({"caption": title, **capture_window(hwnd, path)})
                student_root.after(900, lambda: close_modal(title))
            else:
                student_root.after(250, save_modal)
        student_root.after(700, save_modal)

    student_module.messagebox.showwarning = demo_warning

    def attend():
        app.o_msv.insert(0, "SIM-001")
        app.o_ho_ten.insert(0, "Thí sinh mô phỏng")
        app.xu_ly_diem_danh()

    def exam_site():
        sim_root.title("code.ptit.edu.vn - Google Chrome [MÔ PHỎNG]")
        sim_label.config(text="Trang thi giả lập: code.ptit.edu.vn\nKhông kết nối website thật")
        sim_root.deiconify(); sim_root.lift(); sim_root.focus_force()

    def save_scanner_window():
        path = SCREENSHOTS / "01_ket_qua_quet_gia_lap.png"
        hwnd = ctypes.windll.user32.GetAncestor(student_root.winfo_id(), 2)
        screenshots.append({"caption": "Kết quả quét extension giả lập", **capture_window(hwnd, path)})

    def simulate_ai_window():
        save_scanner_window()
        sim_root.title("ChatGPT - Google Chrome [MÔ PHỎNG]")
        sim_label.config(text="Tab ChatGPT giả lập\nKhông truy cập dịch vụ AI thật")
        sim_root.deiconify(); sim_root.lift(); sim_root.focus_force()

    def simulate_external_site():
        sim_root.title("example.test - Google Chrome [MÔ PHỎNG]")
        sim_label.config(text="Website ngoài giả lập\nexample.test — không có kết nối mạng")
        sim_root.deiconify(); sim_root.lift(); sim_root.focus_force()
        incident_seen["value"] = False
        app.bo_giam_sat.xu_ly_giam_sat()

    def save_dashboard():
        dashboard_root.update_idletasks()
        hwnd = ctypes.windll.user32.GetAncestor(dashboard_root.winfo_id(), 2)
        path = SCREENSHOTS / "04_dashboard_can_ra_soat.png"
        screenshots.append({"caption": "Dashboard ghi nhận tín hiệu giả lập", **capture_window(hwnd, path)})
        results = {
            "simulation_only": True,
            "generated_at_local": time.strftime("%Y-%m-%d %H:%M:%S"),
            "scope": "Synthetic fixtures and simulated window titles; no real extensions or websites used",
            "fixture_ids": {"chrome_allowed": allowed_chrome, "chrome_unapproved": unapproved_chrome,
                            "vscode_allowed": "demo.allowed-helper", "vscode_broken": "demo.broken-metadata"},
            "extensions": app.ket_qua_extension,
            "scan_errors": app.bo_quet.loi_quet,
            "incidents": incidents,
            "screenshots": screenshots,
            "dashboard_payload_localhost": True,
            "not_real_exam_or_violation": True,
        }
        _write_json(RESULTS, results)
        print(json.dumps({"event": "simulation complete", "results": str(RESULTS),
                          "screenshots": screenshots, "rows": len(app.ket_qua_extension),
                          "incidents": incidents}, ensure_ascii=False))
        sim_root.destroy()

    dashboard_root.after(1200, attend)
    dashboard_root.after(2100, exam_site)
    dashboard_root.after(6000, simulate_ai_window)
    dashboard_root.after(10500, simulate_external_site)
    dashboard_root.after(14500, save_dashboard)
    dashboard_root.mainloop()


if __name__ == "__main__":
    main()
