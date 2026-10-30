# Công cụ kiểm kê Extension cho phòng thi

Nguyên mẫu Python/Tkinter nghiên cứu việc kiểm kê extension Google Chrome và Visual Studio Code trên Windows, hiển thị kết quả tại máy thí sinh và gửi thông tin đến dashboard giám thị trong mạng LAN.

## Báo cáo bài tập lớn

Đọc hoặc tải [Báo cáo BTL ExtensionDetector](Bao_cao_BTL_ExtensionDetector.docx). Đây là tài liệu nguồn; các style font, cỡ chữ và giãn dòng của bản gốc được giữ nguyên, gồm style riêng cho tiêu đề, nội dung, caption và footnote.

Cấu trúc báo cáo:

- Mở đầu có **Phương pháp**: nguồn, cách thu thập/phân tích metadata và giới hạn suy luận.
- Chương 1 trình bày cơ sở lý thuyết; các thuật ngữ fingerprinting, CSP, extension ID, heuristic, snapshot và API có footnote thật ở chân trang.
- Chương 2 nhúng **Hình 1: User → Detection Hook → API → Report** và **Hình 2: quy trình whitelist đề xuất**. “Detection Hook” chỉ là nhãn cho điểm kích hoạt scanner hiện có; sơ đồ không biểu thị API/hook trình duyệt mới.
- Chương 3 giữ ma trận kiểm thử, bổ sung mục 3.5.1–3.5.5 về phương pháp thống kê, **Venn (Hình 3)**, **PieChart (Hình 4)**, **BarChart (Hình 5)** và **icon từng extension (Hình 6–10)**.
- **Kết luận & khuyến nghị**, tài liệu tham khảo và phụ lục tổng hợp giới hạn, hướng hoàn thiện và cách đọc biểu đồ.

Mỗi hình có số, tiêu đề, caption giải thích và alt text trong DOCX; hình được giữ cùng caption khi phân trang. Các icon là **placeholder tự vẽ** bằng [generate_figures.py](reports/generate_figures.py), không phải logo chính thức; nguồn được ghi ở từng caption. Các hình PNG được nhúng vào tài liệu, không cần tải ảnh qua mạng khi mở/xuất.

Số liệu trong [example_data.json](reports/example_data.json) **hoàn toàn giả lập**: 4 người U0–U3, 5 extension có ID lấy từ `config.json`, 10 lượt người–extension. Venn so U0 với hợp các tập của U1–U3 (loại U0 khỏi nhóm). PieChart chia số người có mỗi extension cho **10 lượt**; BarChart dùng số người có mỗi extension và tỷ lệ trên **4 người**. Một người chỉ tính một lần cho mỗi cặp nền tảng/ID. Mức phổ biến hay sự khác biệt không chứng minh extension trái phép. Không có kết quả thử nghiệm thực địa nào được suy diễn từ dữ liệu này.

### Xuất PDF và kiểm tra báo cáo

Repo dùng Python/Tkinter, **không có `package.json` hoặc script `npm start`/`npm run build`**. Phần báo cáo dùng Matplotlib/Pillow để vẽ PNG và LibreOffice để xuất tài liệu Word sang PDF; không cần thêm ứng dụng React hay thay đổi detection/API.

Cần Python 3, `matplotlib`, `Pillow`, LibreOffice (`soffice`), Fontconfig (`fc-match`), Poppler (`pdffonts`) và bộ font **Times New Roman** có bản quyền hợp lệ (regular, bold, italic, bold italic). Xuất PDF từ tài liệu nguồn:

```bash
python3 reports/export_pdf.py
```

Lệnh tạo `Bao_cao_BTL_ExtensionDetector.pdf` tại gốc repo, bật PDF có cấu trúc (tagged PDF) để chuyển alt text từ DOCX. Trình xuất kiểm tra font trước và sau khi render, dừng nếu thiếu font hoặc có font chữ thay thế; không ghi đè DOCX. Môi trường hiện tại thiếu Times New Roman, nên **chưa có PDF chính thức bảo toàn font**. Để xem thử bố cục bằng font thay thế có sẵn:

```bash
python3 reports/export_pdf.py --preview --outdir /tmp/extensiondetector-report-preview
```

Tệp `.preview.pdf` chỉ dùng kiểm tra bố cục, không dùng làm bản nộp giữ nguyên font. Khi đã cài đủ font gốc, chạy lại lệnh xuất chính thức và kiểm tra phân trang lần cuối. Font của báo cáo Word không bị thay đổi để khắc phục thiếu font trên máy xuất.

Có thể tái tạo PNG minh họa bằng `python3 reports/generate_figures.py` (Matplotlib dùng font có sẵn để raster hóa nhãn hình). DOCX đã nhúng sẵn hình; nếu sửa dữ liệu/PNG, cần cập nhật cả hình nhúng, số liệu và caption trong DOCX cho đồng nhất. Danh mục được cập nhật theo tên mục/hình, không giữ các số trang cache cũ. Thông tin học phần và sinh viên được giữ nguyên; các thử nghiệm chưa thực hiện vẫn được ghi rõ.

## Thành phần

- `scanner.py`: Đọc metadata extension từ các thư mục Chrome/VS Code mặc định.
- `main.py`: Giao diện thí sinh, điểm danh, quét khi bắt đầu ca thi và gửi snapshot.
- `reporter.py`: Tạo thông tin máy/thời gian, tìm máy chủ qua UDP và gửi JSON qua HTTP.
- `ai_monitor.py`: Theo dõi tiêu đề cửa sổ đang hoạt động bằng heuristic.
- `server_dashboard.py`: Giao diện dashboard và máy chủ nhận thông tin trong mạng LAN.
- `config.json`: Chứa danh sách ID extension Chrome và VS Code mẫu.

## Chạy thử trên Windows

Cần cài Python 3 và bật thành phần Tkinter. Mở hai cửa sổ PowerShell tại thư mục dự án:

```powershell
python server_dashboard.py
```

Trong cửa sổ PowerShell thứ hai:

```powershell
python main.py
```

Máy chạy ứng dụng thí sinh và máy giám thị cần kết nối cùng mạng LAN để cơ chế UDP broadcast và HTTP hoạt động. Nếu chạy trên các máy riêng, cho phép kết nối các cổng UDP 5001 và TCP 5000 trong mạng thử nghiệm. Chỉ chạy thử trong môi trường được phép, với tài khoản và dữ liệu thử riêng.

## Giới hạn và lưu ý an toàn

Đây là nguyên mẫu nghiên cứu, **chưa sẵn sàng triển khai cho kỳ thi thật**:

- Scanner hiện phân loại bằng một số heuristic về từ khóa và metadata; chưa đọc và đối chiếu whitelist trong `config.json`. Vì vậy, trạng thái hiển thị chưa phải kết quả kiểm tra chính sách được phép.
- Scanner chỉ dò một số thư mục mặc định, chưa bảo đảm bao phủ mọi profile hoặc vị trí cài tùy chỉnh. Giao diện chỉ quét khi ca thi bắt đầu, chưa theo dõi extension được cài sau đó.
- Kết nối dashboard hiện dùng HTTP và UDP chưa có xác thực; dữ liệu dashboard chưa được lưu bền vững.
- `main.py` hiện có mật khẩu giám thị viết cứng và nhánh đóng ứng dụng/nhập sai có thể gọi lệnh tắt máy Windows. **Không sử dụng nhánh này trên máy đang làm việc.** Cần loại bỏ hành vi tắt máy và gia cố xác thực trước khi thử nghiệm thực tế.
- Cảnh báo tự động chỉ là tín hiệu để giám thị xem xét, không tự chứng minh hành vi vi phạm. Cần thông báo rõ phạm vi thu thập, bảo vệ dữ liệu cá nhân và tuân thủ quy định của đơn vị tổ chức.
