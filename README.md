# Fishing Corner

Backend giới thiệu và quản lý dụng cụ câu cá. Khách xem, tìm và lọc sản phẩm. Quản trị viên đăng nhập bằng Firebase Authentication để cập nhật danh mục hàng hóa qua REST API. Dữ liệu nghiệp vụ nằm trong Cloud Firestore.

## 1. Cài môi trường

Các lệnh dưới đây dùng PowerShell tại thư mục có `manage.py`. Môi trường đã kiểm thử dùng Python 3.14, Node.js 22 và Java 22. Python chạy backend. Node.js và Java chạy công cụ kiểm thử cục bộ.

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd install --prefix .tools --no-save firebase-tools@14.27.0 newman@6.2.3
Copy-Item .env.example .env
.\.venv\Scripts\python manage.py check
.\.venv\Scripts\python manage.py collectstatic --noinput
```

Chỉ sao chép `.env.example` lần đầu để giữ cấu hình riêng của bạn. Cấu hình mẫu dùng project cục bộ `demo-fishing-corner`. Bạn có thể hoàn thành toàn bộ bài thực hành bằng emulator mà không cần khóa dịch vụ. Firestore tạo collection khi ghi document đầu tiên nên dự án không cần chạy `migrate`.

## 2. Khởi động Firebase cục bộ

Trong cửa sổ PowerShell thứ nhất, chạy lệnh sau và chờ dòng **All emulators ready**. Giữ cửa sổ này mở trong lúc sử dụng API. Lần chạy đầu cần Internet để tải Firestore Emulator.

```powershell
.\.tools\node_modules\.bin\firebase.cmd emulators:start --only auth,firestore --project demo-fishing-corner
```

Auth lắng nghe tại cổng 9099, Firestore tại cổng 8080. Muốn giữ dữ liệu giữa các lần chạy, thêm `--export-on-exit=./firebase-export` khi khởi động. Từ lần tiếp theo thêm cả `--import=./firebase-export`.

## 3. Tạo dữ liệu mẫu và chạy Django

Trong cửa sổ PowerShell thứ hai, tại cùng thư mục dự án, chạy các lệnh dưới đây.

```powershell
.\.venv\Scripts\python -X utf8 manage.py seed_demo
.\.venv\Scripts\python manage.py runserver 127.0.0.1:8000
```

Mở <http://127.0.0.1:8000/> để sử dụng Swagger UI trong trình duyệt. Mở <http://127.0.0.1:8000/api/products/> để xem danh sách JSON, hoặc <http://127.0.0.1:8000/api/products/can-carbon-240/> để xem chi tiết sản phẩm mẫu. Lệnh mẫu có thể chạy lại trên cùng emulator.

| Vai trò trên emulator | Email | Mật khẩu mẫu |
| --- | --- | --- |
| Quản trị viên | `admin@fishing.example` | `FishingDemo123!` |
| Người dùng thường | `user@fishing.example` | `FishingDemo123!` |

## 4. Xây dựng các thành phần theo thứ tự

1. **Cấu hình Django.** `manage.py` nạp `fishing_corner/settings.py`. Đăng ký DRF và app `catalog`, cấu hình JSON, múi giờ và lớp xác thực Bearer. `fishing_corner/urls.py` ánh xạ URL vào view.
2. **Kết nối Firebase.** `catalog/firebase.py` khởi tạo Firebase Admin SDK với project ID. Ở chế độ cục bộ, hai biến host trong `.env` chuyển Auth và Firestore đến emulator. Khi dùng đám mây, SDK lấy Application Default Credentials. Mỗi tiến trình dùng chung một Firebase app.
3. **Ánh xạ ERD.** Dùng năm collection cùng tên thực thể. Khóa chính trùng với document ID. Các trường khóa ngoại chứa ID dạng chuỗi. Bảng trường và quan hệ nằm trong [báo cáo](docs/bao-cao.md).
4. **Kiểm tra dữ liệu.** `catalog/serializers.py` khai báo kiểu, trường bắt buộc và giá trị mặc định. Giá dùng số nguyên VND. API từ chối giá âm, tham số không hợp lệ và các trường do máy chủ quản lý.
5. **Đọc và ghi sản phẩm.** `catalog/products.py` lọc theo danh mục và trạng thái trên Firestore, so khớp tên tiếng Việt rồi phân trang. Khi ghi, transaction kiểm tra danh mục, thương hiệu và cập nhật sản phẩm cùng các thông số. Khi xóa, transaction xóa cả các thông số đi kèm.
6. **Xác thực và phân quyền.** `catalog/views.py` gửi email và mật khẩu đến Firebase Auth. `catalog/authentication.py` kiểm tra ID token và đọc hồ sơ theo UID. Lần đăng nhập đầu tạo hồ sơ với quyền `user`. Vai trò `admin` được cấp qua lệnh quản trị. API lấy mã người tạo từ phiên đăng nhập.
7. **Kiểm thử qua HTTP.** Chạy các yêu cầu ở bước 6 để kiểm tra từ URL Django đến document thực tế trong emulator.

## 5. Gọi REST API

Mọi đường dẫn có dấu `/` ở cuối. Yêu cầu có body dùng `Content-Type: application/json`. Đăng nhập trả về `idToken`, `expiresIn` tính bằng giây và `user`. Với yêu cầu cần đăng nhập, gửi header `Authorization: Bearer <idToken>`.

| Phương thức và đường dẫn | Quyền | Kết quả |
| --- | --- | --- |
| `POST /api/auth/login/` | Công khai | Nhận token bằng `email`, `password` |
| `GET /api/auth/me/` | Đã đăng nhập | Xem hồ sơ của chính mình |
| `POST /api/auth/logout/` | Đã đăng nhập | Thu hồi các phiên của tài khoản, trả 204 |
| `GET /api/categories/`, `GET /api/brands/` | Công khai | Liệt kê danh mục, thương hiệu |
| `POST /api/categories/`, `POST /api/brands/` | Admin | Tạo danh mục hoặc thương hiệu, trả 201 |
| `GET /api/products/` | Công khai | Danh sách sản phẩm đang hiển thị |
| `GET /api/products/{id}/` | Công khai | Chi tiết có `ThongSoKyThuat`. Admin có thể đọc sản phẩm ẩn |
| `POST /api/products/` | Admin | Tạo sản phẩm, trả 201 |
| `PUT /api/products/{id}/` | Admin | Thay toàn bộ dữ liệu có thể chỉnh sửa |
| `PATCH /api/products/{id}/` | Admin | Sửa các trường được gửi |
| `DELETE /api/products/{id}/` | Admin | Xóa sản phẩm và thông số, trả 204 |

**Tìm kiếm và lọc.** Ví dụ `GET /api/products/?q=can%20cau&category=can-cau&limit=10`. Tham số `q` khớp một phần tên, bỏ qua dấu và chữ hoa. `category` nhận `MaDanhMuc`. API trả `{"results": [...], "next": null}`. Khi `next` có giá trị, giữ nguyên bộ lọc và truyền giá trị này vào `after` để lấy trang kế. Thứ tự theo mã document. Mặc định 20 sản phẩm mỗi trang, tối đa 100. Admin dùng `include_hidden=true` để lấy cả hàng đã ẩn.

**Ví dụ tạo sản phẩm.** Gửi JSON sau đến `POST /api/products/` với token admin. Thay hai mã tham chiếu bằng ID có trong danh mục và thương hiệu của môi trường đang dùng.

```json
{
  "MaDanhMuc": "can-cau",
  "MaThuongHieu": "song-viet",
  "TenSanPham": "Cần câu du lịch",
  "Gia": 420000,
  "MoTa": "Cần hai khúc, dễ mang theo.",
  "HinhAnh": "",
  "TrangThai": true,
  "ThongSoKyThuat": [
    {"TenThongSo": "Chiều dài", "GiaTri": "2.7", "DonVi": "m"}
  ]
}
```

Khi PATCH, bỏ qua `ThongSoKyThuat` để giữ các thông số cũ. Gửi một mảng để thay toàn bộ thông số, hoặc `[]` để xóa hết. Mỗi sản phẩm có tối đa 50 thông số. PUT áp dụng giá trị mặc định cho các trường tùy chọn bị bỏ qua. Cả hai phương thức giữ mã người tạo và thời điểm tạo.

Để tạo danh mục, gửi `{"TenDanhMuc":"Máy câu","MoTa":""}`. Để tạo thương hiệu, gửi `{"TenThuongHieu":"Sông Xanh","QuocGia":"Việt Nam","MoTa":""}`. API trả về mã mới trong `MaDanhMuc` hoặc `MaThuongHieu`.

**Đọc mã lỗi.** 400 báo dữ liệu hoặc tham chiếu sai. 401 yêu cầu đăng nhập lại. 403 báo tài khoản thiếu quyền hoặc hồ sơ đã bị khóa. 404 báo sản phẩm không tồn tại hoặc đang ẩn với khách. 503 báo sự cố dịch vụ Firebase. Sau đăng xuất, xóa token ở ứng dụng khách. Firebase ghi thời điểm xác thực theo giây nên nếu đăng nhập lại trong đúng giây vừa đăng xuất, hãy thử lại ở giây kế tiếp.

## 6. Kiểm thử bằng Swagger UI hoặc Postman

Swagger UI mở tại <http://127.0.0.1:8000/api/docs/>. Trước tiên chạy Firebase Emulator, tạo dữ liệu bằng `seed_demo`, rồi chạy Django. Trong trang Swagger, mở `GET /api/products/`, bấm **Try it out** rồi **Execute**. Để thử đăng nhập, mở `POST /api/auth/login/`, nhập `admin@fishing.example` và `FishingDemo123!`, rồi bấm **Execute**. Sao chép `idToken` trong phản hồi, bấm **Authorize** ở đầu trang và dán token. Khi đó bạn có thể thử các thao tác tạo, sửa và xóa. Trang tài liệu API không cần cài Postman.

Biểu tượng ổ khóa ở cạnh một API chỉ thể hiện yêu cầu xác thực được khai báo trong Swagger. Sau khi dán token, bấm **Close**, mở dòng API, bấm **Try it out** rồi **Execute**. Token của tài khoản `user` dùng được với `GET /api/auth/me/` và `POST /api/auth/logout/`. Các lệnh GET danh mục, thương hiệu và sản phẩm mở công khai. Các lệnh POST, PUT, PATCH, DELETE quản lý dữ liệu yêu cầu token của tài khoản `admin`; token `user` sẽ nhận HTTP 403.

Nếu muốn chạy bộ kiểm thử tự động, import hai tệp JSON vào Postman theo các bước dưới đây.

1. Hoàn thành bước 2 và 3. Trong Postman, dùng **Import** cho cả hai tệp JSON trong thư mục `postman/`.
2. Chọn environment **Fishing Corner Local** rồi mở collection **Fishing Corner · Kiểm thử backend**.
3. Chọn **Run collection**, giữ thứ tự yêu cầu và chạy một vòng. Collection tự lấy token của hai vai trò, lưu ID sản phẩm vừa tạo rồi xóa sản phẩm thử ở cuối.
4. Xem mã HTTP và từng assertion trong kết quả. Chi tiết phạm vi và kết quả đã chạy nằm trong [báo cáo](docs/bao-cao.md).

Để chạy tự động từ đầu, dừng hai emulator đang chạy thủ công, rồi dùng các lệnh sau tại thư mục dự án. Script tạo dữ liệu mẫu, mở Django trên một cổng trống, chạy collection bằng Newman và đối chiếu các khóa ngoại của thông số sau khi xóa.

```powershell
$env:Path = (Join-Path $PWD '.tools\node_modules\.bin') + ';' + $env:Path
firebase.cmd emulators:exec --only auth,firestore --project demo-fishing-corner '.venv\Scripts\python.exe -X utf8 scripts\check_emulators.py'
```

## 7. Kết nối Firebase Cloud

1. Tạo một Firebase project dành cho Fishing Corner. Trong **Authentication → Sign-in method**, bật **Email/Password**. Tại **Users**, tạo tài khoản bằng email và mật khẩu riêng.
2. Trong **Firestore Database**, tạo cơ sở dữ liệu Native mode tên `(default)`. Trong **Project settings**, đăng ký một Web App và lấy `projectId`, `apiKey` từ cấu hình web.
3. Sửa `.env` của backend. Đặt `FIREBASE_PROJECT_ID` và `FIREBASE_WEB_API_KEY` theo project vừa tạo. Xóa cả hai biến emulator trong file và trong môi trường shell. Thiết lập `DJANGO_ALLOWED_HOSTS` cho hostname của backend và `DJANGO_SECRET_KEY` riêng cho máy chủ.
4. Cấp cho danh tính chạy backend quyền đọc/ghi Firestore và đọc/thu hồi phiên Authentication. Trên hạ tầng Google có thể gắn service account vào dịch vụ chạy Django. Trên máy phát triển, đặt `GOOGLE_APPLICATION_CREDENTIALS` trỏ đến tệp JSON của service account ở ngoài thư mục mã nguồn.
5. Trên **project riêng vừa tạo**, đăng nhập Firebase CLI bằng `firebase.cmd login` và triển khai cấu hình đã cung cấp bằng `firebase.cmd deploy --only firestore:rules,firestore:indexes --project YOUR_PROJECT_ID`. Các rules giới hạn truy cập trực tiếp từ client. Backend dùng IAM của service account. Chờ chỉ mục sẵn sàng trước khi thử bộ lọc kết hợp.
6. Cấp quyền bằng `.\.venv\Scripts\python manage.py set_role EMAIL_CUA_BAN admin`. Khởi động lại Django sau khi đổi cấu hình. Đăng nhập bằng email thật, tạo danh mục và thương hiệu qua API, sau đó dùng hai ID nhận được để tạo sản phẩm. Đổi quyền về người dùng thường bằng cùng lệnh với đối số cuối `user`.
7. Kiểm tra lại qua API danh sách, chi tiết và Firestore Console. Nếu đưa backend lên Internet, phục vụ WSGI `fishing_corner.wsgi:application` qua HTTPS để bảo vệ mật khẩu và Bearer token trên đường truyền.

Hướng dẫn chính thức về cấu hình cloud, xác thực token và vận hành emulator. [Firebase Admin SDK](https://firebase.google.com/docs/admin/setup) · [Firebase Auth REST API](https://firebase.google.com/docs/reference/rest/auth) · [Kiểm tra ID token](https://firebase.google.com/docs/auth/admin/verify-id-tokens) · [Quản lý phiên](https://firebase.google.com/docs/auth/admin/manage-sessions) · [Firestore Emulator](https://firebase.google.com/docs/emulator-suite/connect_firestore) · [Auth Emulator](https://firebase.google.com/docs/emulator-suite/connect_auth)
