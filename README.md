# Công cụ kiểm kê Extension cho phòng thi

Nguyên mẫu Python/Tkinter nghiên cứu việc kiểm kê extension Google Chrome và Visual Studio Code trên Windows, hiển thị kết quả tại máy thí sinh và gửi thông tin đến dashboard giám thị trong mạng LAN.

## Báo cáo bài tập lớn

Đọc hoặc tải [Báo cáo BTL ExtensionDetector](BaoCaoExtension.docx).

Báo cáo trình bày cơ sở lý thuyết, kiến trúc, mã nguồn chính và kết quả mô phỏng bằng fixture tổng hợp. Các số đo mô phỏng được phân biệt với kết quả thử nghiệm trên máy/phòng thi thật.

## Thành phần

- `scanner.py`: Đọc metadata extension Chrome/VS Code, phân loại theo allowlist trong `config.json`, ghi nhận trạng thái chưa xác định và lỗi quét.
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

- Scanner hiện đọc một số profile Chrome mặc định và thư mục extension VS Code mặc định hoặc theo cấu hình; chưa bao phủ mọi profile, user, bản portable/Insider hay mọi vị trí cài tùy chỉnh. Giao diện quét khi bắt đầu ca thi, chưa theo dõi extension cài sau đó.
- Heuristic từ khóa/quyền khai báo chỉ tạo tín hiệu rà soát, có thể có dương tính giả hoặc âm tính giả; metadata không chứng minh hành vi runtime.
- Kết nối dashboard dùng HTTP và UDP chưa có xác thực; dữ liệu dashboard chưa được lưu bền vững. Không triển khai trong kỳ thi thật trước khi bổ sung xác thực, mã hóa và quy trình lưu trữ phù hợp.
- Các ảnh và số đo mô phỏng trong báo cáo dùng fixture tổng hợp, không phải kết quả trên máy thí sinh thật.
- Cảnh báo tự động chỉ là tín hiệu để giám thị xem xét, không tự chứng minh hành vi vi phạm. Cần thông báo rõ phạm vi thu thập, bảo vệ dữ liệu cá nhân và tuân thủ quy định của đơn vị tổ chức.
