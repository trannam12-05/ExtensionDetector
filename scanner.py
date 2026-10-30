import json
import os
import re


class BoQuetExtension:
    """Kiểm kê extension và đối chiếu theo ID với allowlist."""

    DUOC_PHEP = "ĐƯỢC PHÉP"
    CHUA_PHE_DUYET = "CHƯA ĐƯỢC PHÊ DUYỆT"
    KHONG_XAC_DINH = "KHÔNG XÁC ĐỊNH"

    def __init__(self, duong_dan_cau_hinh="config.json"):
        self.duong_dan_cau_hinh = duong_dan_cau_hinh
        if not os.path.isabs(self.duong_dan_cau_hinh):
            self.duong_dan_cau_hinh = os.path.join(os.path.dirname(os.path.abspath(__file__)), self.duong_dan_cau_hinh)
        self.duong_dan_appdata = os.environ.get("LOCALAPPDATA", "")
        self.duong_dan_userprofile = os.environ.get("USERPROFILE", "")
        self.loi_quet = []
        self.chinh_sach_loi = None
        self.cau_hinh = self._doc_cau_hinh()

    def _doc_cau_hinh(self):
        try:
            with open(self.duong_dan_cau_hinh, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("Cấu hình phải là một JSON object")
            for key in ("chrome_whitelist", "vscode_whitelist"):
                values = data.get(key)
                if not isinstance(values, list) or any(not isinstance(x, str) for x in values):
                    raise ValueError(f"{key} phải là danh sách chuỗi")
            return data
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self.chinh_sach_loi = f"Không đọc được allowlist: {exc}"
            return {}

    @staticmethod
    def _doc_json(path):
        with open(path, "r", encoding="utf-8-sig") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("Metadata phải là JSON object")
        return data

    @staticmethod
    def _chon_phien_ban(id_dir, directories):
        """Ưu tiên phiên bản khai báo trong manifest; fallback so sánh tên số."""
        def key(name):
            parts = re.findall(r"\d+|\D+", name)
            return tuple((0, int(p)) if p.isdigit() else (1, p.casefold()) for p in parts)
        if not directories:
            return None
        candidates = []
        for directory in directories:
            try:
                manifest = BoQuetExtension._doc_json(os.path.join(id_dir, directory, "manifest.json"))
                declared = str(manifest.get("version", ""))
                if declared:
                    candidates.append((key(declared), key(directory), directory))
            except (OSError, ValueError, json.JSONDecodeError):
                continue
        return max(candidates)[2] if candidates else max(directories, key=key)

    def _phan_loai(self, platform_key, extension_id, metadata_ok=True, signal=""):
        if not metadata_ok:
            return self.KHONG_XAC_DINH, signal or "Metadata không đọc được"
        if self.chinh_sach_loi:
            return self.KHONG_XAC_DINH, self.chinh_sach_loi
        allowlist = {x.casefold() for x in self.cau_hinh.get(platform_key, [])}
        if extension_id and extension_id.casefold() in allowlist:
            ly_do = "Khớp ID trong allowlist"
            if signal:
                ly_do += f"; tín hiệu cần rà soát: {signal}"
            return self.DUOC_PHEP, ly_do
        if not extension_id:
            return self.KHONG_XAC_DINH, "Thiếu định danh để đối chiếu allowlist"
        ly_do = "ID không có trong allowlist"
        if signal:
            ly_do += f"; tín hiệu cần rà soát: {signal}"
        return self.CHUA_PHE_DUYET, ly_do

    @staticmethod
    def _tin_hieu_chrome(metadata):
        text = f"{metadata.get('name', '')} {metadata.get('description', '')}".casefold()
        keywords = ("copilot", "chatgpt", "openai", "gemini", "claude", "deepseek", "codeium", "tabnine", "blackbox", "cursor")
        for word in keywords:
            if word in text:
                return f"Từ khóa {word} trong metadata"
        permissions = metadata.get("permissions", [])
        host_permissions = metadata.get("host_permissions", [])
        permissions = (permissions if isinstance(permissions, list) else []) + (host_permissions if isinstance(host_permissions, list) else [])
        for permission in permissions:
            value = str(permission).casefold()
            if value in {"webrequest", "webrequestblocking", "declarativenetrequest", "<all_urls>", "http://*/*", "https://*/*"} or value.startswith(("http://", "https://", "*://")):
                return f"Khai báo quyền/host {permission}"
        return ""

    @staticmethod
    def _tin_hieu_vscode(metadata):
        text = " ".join(str(metadata.get(k, "")) for k in ("name", "displayName", "description", "keywords")).casefold()
        for word in ("copilot", "chatgpt", "openai", "gemini", "claude", "deepseek", "codeium", "tabnine", "blackbox", "cursor"):
            if word in text:
                return f"Từ khóa {word} trong metadata"
        contributes = metadata.get("contributes", {})
        if isinstance(contributes, dict):
            for key in ("chatParticipants", "languageModelTools", "interactiveSession"):
                if key in contributes:
                    return f"Khai báo VS Code API {key}"
        return ""

    def _ban_ghi_loi(self, platform, path, message):
        self.loi_quet.append({"loai": platform, "duong_dan": path, "loi": str(message)})

    def quet_chrome(self, user_data_dir=None):
        results = []
        root = user_data_dir or self.cau_hinh.get("chrome_user_data_dir") or os.path.join(self.duong_dan_appdata, "Google", "Chrome", "User Data")
        if not os.path.isdir(root):
            self._ban_ghi_loi("Google Chrome", root, "Không tìm thấy hoặc không truy cập được User Data")
            return results
        try:
            profiles = ["Default"] + sorted(n for n in os.listdir(root) if n.startswith("Profile ") and os.path.isdir(os.path.join(root, n)))
        except OSError as exc:
            self._ban_ghi_loi("Google Chrome", root, exc)
            return results
        for profile in profiles:
            ext_root = os.path.join(root, profile, "Extensions")
            if not os.path.isdir(ext_root):
                continue
            try:
                extension_ids = os.listdir(ext_root)
            except OSError as exc:
                self._ban_ghi_loi("Google Chrome", ext_root, exc)
                continue
            for extension_id in extension_ids:
                id_dir = os.path.join(ext_root, extension_id)
                if not os.path.isdir(id_dir):
                    continue
                try:
                    versions = [n for n in os.listdir(id_dir) if os.path.isdir(os.path.join(id_dir, n))]
                    version_dir = self._chon_phien_ban(id_dir, versions)
                    if not version_dir:
                        raise FileNotFoundError("Không tìm thấy thư mục phiên bản")
                    manifest_path = os.path.join(id_dir, version_dir, "manifest.json")
                    metadata = self._doc_json(manifest_path)
                    version = str(metadata.get("version", version_dir))
                    name = str(metadata.get("name", extension_id))
                    status, reason = self._phan_loai("chrome_whitelist", extension_id, signal=self._tin_hieu_chrome(metadata))
                except (OSError, ValueError, json.JSONDecodeError) as exc:
                    version, name = "N/A", extension_id
                    status, reason = self._phan_loai("chrome_whitelist", extension_id, metadata_ok=False, signal=str(exc))
                    self._ban_ghi_loi("Google Chrome", id_dir, exc)
                results.append({"loai": "Google Chrome", "id": extension_id, "ten": name, "phien_ban": version,
                                "trang_thai": status, "ly_do": reason, "duong_dan": id_dir, "profile": profile})
        return results

    def quet_vscode(self, extensions_dir=None):
        results = []
        root = extensions_dir or self.cau_hinh.get("vscode_extensions_dir") or os.path.join(self.duong_dan_userprofile, ".vscode", "extensions")
        if not os.path.isdir(root):
            self._ban_ghi_loi("VS Code", root, "Không tìm thấy hoặc không truy cập được thư mục extensions")
            return results
        try:
            directories = os.listdir(root)
        except OSError as exc:
            self._ban_ghi_loi("VS Code", root, exc)
            return results
        for folder in directories:
            path = os.path.join(root, folder)
            if not os.path.isdir(path):
                continue
            package_path = os.path.join(path, "package.json")
            try:
                metadata = self._doc_json(package_path)
                name = str(metadata.get("name", ""))
                publisher = str(metadata.get("publisher", ""))
                extension_id = f"{publisher}.{name}" if publisher and name else ""
                display_name = str(metadata.get("displayName", name or folder))
                version = str(metadata.get("version", "N/A"))
                status, reason = self._phan_loai("vscode_whitelist", extension_id, signal=self._tin_hieu_vscode(metadata))
            except (OSError, ValueError, json.JSONDecodeError) as exc:
                extension_id, display_name, version = folder, folder, "N/A"
                status, reason = self._phan_loai("vscode_whitelist", extension_id, metadata_ok=False, signal=str(exc))
                self._ban_ghi_loi("VS Code", path, exc)
            results.append({"loai": "VS Code", "id": extension_id or folder, "ten": display_name,
                            "phien_ban": version, "trang_thai": status, "ly_do": reason,
                            "duong_dan": path, "profile": "Default"})
        return results

    def quet_toan_bo(self):
        self.loi_quet = []
        self.cau_hinh = self._doc_cau_hinh()
        return self.quet_chrome() + self.quet_vscode()
