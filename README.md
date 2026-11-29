# Thư viện Mộc Thư — Django

Website quản lý thư viện dành cho đồ án sinh viên. Giao diện tiếng Việt xanh dương – trắng, có trang chủ, danh sách/chi tiết sách, tài khoản độc giả, mượn-trả sách và trang quản trị.

## 1. Yêu cầu

- Python 3.10 trở lên (khuyến nghị Python 3.12)
- pip
- Trình duyệt web hiện đại

## 2. Cài đặt và chạy trên Windows

Mở Terminal / PowerShell trong thư mục dự án:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Mở `http://127.0.0.1:8000/` để xem website.

Nếu PowerShell chặn kích hoạt môi trường ảo, có thể chạy trực tiếp:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

## 3. Cài đặt trên macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## 4. Sử dụng

- Trang chủ: `/`
- Danh sách sách: `/sach/`
- Đăng ký: `/dang-ky/`
- Đăng nhập: `/dang-nhap/`
- Sách đã mượn: `/muon-sach-cua-toi/` (yêu cầu đăng nhập)
- Dashboard quản trị: `/quan-tri/` (yêu cầu tài khoản staff)
- Django Admin: `/django-admin/`

Đăng nhập Django Admin bằng tài khoản được tạo qua `createsuperuser`. Trong Admin, thêm thể loại trước rồi thêm sách. Có thể quản lý sách, thể loại, phiếu mượn và người dùng.

Tài khoản đăng ký thông thường chỉ có quyền độc giả. Để cấp quyền quản trị, vào Django Admin → Users → chọn tài khoản → bật `Staff status`.

## 5. Quy tắc mượn sách hiện tại

- Mỗi tài khoản được có tối đa 5 phiếu mượn chưa trả.
- Hạn trả mặc định là 14 ngày kể từ ngày mượn.
- Không thể mượn cuốn sách nếu số bản còn bằng 0.
- Không thể mượn cùng một đầu sách lần nữa khi phiếu mượn trước chưa trả.
- Khi trả sách, hệ thống ghi ngày trả và tăng số bản còn, không vượt quá tổng số bản.
- Trạng thái quá hạn được tính tự động khi hiển thị nếu hạn trả đã qua; dữ liệu gốc vẫn giữ `BORROWED` để có thể ghi nhận trả bình thường.

## 6. Các mô hình dữ liệu

- `Category`: tên thể loại, mô tả.
- `Book`: tên, tác giả, thể loại, ISBN, nhà xuất bản, năm xuất bản, mô tả, ảnh bìa, tổng số bản và số bản còn.
- `BorrowRecord`: sách, độc giả, ngày mượn, hạn trả, ngày trả, trạng thái, ghi chú.
- `User`: sử dụng hệ thống xác thực có sẵn của Django.

## 7. Ghi chú trước khi triển khai thật

Đây là bản khởi đầu cho môi trường học tập/demo. Trước khi đưa lên Internet, hãy đổi `SECRET_KEY`, tắt `DEBUG`, cấu hình `ALLOWED_HOSTS`, HTTPS, sao lưu dữ liệu và rà soát quy trình phân quyền. SQLite phù hợp đồ án nhỏ; có thể chuyển sang PostgreSQL khi triển khai nhiều người dùng. Ảnh bìa hiện nhận đường dẫn URL; CSS sử dụng Google Fonts và ảnh banner Unsplash nên cần Internet để tải các tài nguyên đó.
