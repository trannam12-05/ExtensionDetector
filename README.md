# Công cụ kiểm kê Extension cho phòng thi

Nguyên mẫu Python/Tkinter nghiên cứu việc kiểm kê extension Google Chrome và Visual Studio Code trên Windows, hiển thị kết quả tại máy thí sinh và gửi thông tin đến dashboard giám thị trong mạng LAN.

## Báo cáo bài tập lớn

Đọc hoặc tải [Báo cáo BTL ExtensionDetector](Bao_cao_BTL_ExtensionDetector.docx).

Báo cáo trình bày cơ sở lý thuyết, các module hiện có, thiết kế whitelist, ma trận kiểm thử và các hạn chế được xác định khi rà soát mã nguồn. Thông tin học phần và sinh viên đã được điền; kết quả thử nghiệm chưa thực hiện được đánh dấu rõ trong báo cáo.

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
