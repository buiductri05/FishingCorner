# Báo cáo kết quả thực hiện Fishing Corner

**Đề tài:** Xây dựng website giới thiệu và quản lý dụng cụ câu cá sử dụng Python Django và Firebase.

**Sản phẩm bàn giao:** Backend REST API, mã nguồn, dữ liệu minh họa, bộ kiểm thử Postman và [hướng dẫn xây dựng, chạy ứng dụng](../README.md).

## 1. Mục tiêu và phạm vi

Fishing Corner phục vụ hai công việc chính. Khách tra cứu dụng cụ theo tên, danh mục và đọc thông số trước khi lựa chọn. Quản trị viên quản lý giá, hình ảnh, mô tả, trạng thái hiển thị và thông số của từng sản phẩm. Một ứng dụng web có thể dùng trực tiếp các API JSON này.

## 2. Kiến trúc

Postman hoặc giao diện web gửi HTTP đến Django REST Framework. Serializer kiểm tra dữ liệu đầu vào. Firebase Authentication xác minh thông tin đăng nhập và cấp ID token. Với yêu cầu có token, Django kiểm tra tính hợp lệ, tình trạng thu hồi và hồ sơ người dùng trước khi xử lý. Firebase Admin SDK đọc và ghi dữ liệu Firestore.

Ví dụ, khi quản trị viên tạo một cần câu, backend kiểm tra mã danh mục và thương hiệu, lấy UID từ phiên đăng nhập, cấp mã sản phẩm rồi ghi sản phẩm cùng các thông số trong một transaction. Lần đọc danh sách chỉ lấy thông tin tóm tắt. Lần đọc chi tiết trả thêm các thông số thuộc đúng mã sản phẩm.

## 3. Chuyển ERD sang Cloud Firestore

| Collection | Khóa chính | Trường nghiệp vụ và liên kết |
| --- | --- | --- |
| `NGUOIDUNG` | `MaNguoiDung`, trùng UID của Firebase Auth | `HoTen`, `Email`, `VaiTro`, `TrangThai`, `NgayTao` |
| `DANHMUC` | `MaDanhMuc` | `TenDanhMuc`, `MoTa` |
| `THUONGHIEU` | `MaThuongHieu` | `TenThuongHieu`, `QuocGia`, `MoTa` |
| `SANPHAM` | `MaSanPham` | `MaDanhMuc`, `MaThuongHieu`, `MaNguoiDung`, `TenSanPham`, `Gia`, `HinhAnh`, `MoTa`, `TrangThai`, `NgayTao`, `NgayCapNhat` |
| `THONGSOKYTHUAT` | `MaThongSo` | `MaSanPham`, `TenThongSo`, `GiaTri`, `DonVi` |

Mỗi sản phẩm thuộc một danh mục, mang một thương hiệu và có một người tạo. Mỗi quan hệ này cho phép nhiều sản phẩm tham chiếu cùng một document cha. Sản phẩm có thể có từ 0 đến 50 thông số. Backend kiểm tra tham chiếu và xóa các thông số cùng sản phẩm trong một giao dịch.

Mã và giá trị thông số dùng kiểu chuỗi. `Gia` là số nguyên VND. `TrangThai` là boolean. Các trường thời gian dùng timestamp trong Firestore và trả về dạng ISO 8601 qua JSON. Trên hồ sơ người dùng, backend bổ sung mốc nội bộ `ThuHoiLuc` khi đăng xuất để từ chối cả token phát trong cùng giây. Mật khẩu do Firebase Authentication quản lý.

## 4. Kết quả chức năng

| Yêu cầu | Kết quả quan sát |
| --- | --- |
| Danh sách và chi tiết | Khách đọc được sản phẩm đang hiển thị. Chi tiết trả về thông số kỹ thuật. Sản phẩm đã ẩn trả 404 cho khách. |
| Tìm kiếm và lọc | Từ khóa không dấu tìm được tên có dấu. Đổi sang danh mục khác trả danh sách trống. Con trỏ lấy được trang kế tiếp. |
| Đăng nhập và phân quyền | Firebase Auth cấp token cho hai vai trò. Yêu cầu sửa từ người dùng thường trả 403. Khách tạo sản phẩm nhận 401. |
| CRUD sản phẩm | Tạo trả 201. PATCH giá giữ thông số cũ. PUT thay tập thông số. DELETE trả 204. Đọc lại sau xóa nhận 404. |
| Kiểm tra dữ liệu | API từ chối giá âm và mã danh mục không tồn tại với mã 400. |
| Đăng xuất | API trả 204. Dùng lại token vừa đăng xuất để đọc hồ sơ trả 401. |

## 5. Bằng chứng kiểm thử

Ngày 10/12/2026, bộ kiểm thử chạy trên Windows với Python 3.14.0, Django 5.2.20, Django REST Framework 3.18.3 và Firebase Admin SDK 7.8.0. Firebase CLI 14.27.0 khởi động Auth Emulator và Firestore Emulator cho project `demo-fishing-corner`. Newman 6.2.3 gửi request từ chính collection bàn giao qua HTTP đến Django.

| Phép kiểm tra | Kết quả |
| --- | --- |
| `manage.py check` | 0 vấn đề cấu hình Django được phát hiện |
| `pip check` | Các phụ thuộc đã cài tương thích |
| Chạy toàn bộ Postman collection | 28 yêu cầu, 46 assertion đạt, 0 thất bại |
| Đối chiếu Firestore sau khi xóa | Mọi document thông số còn lại đều có sản phẩm cha |

Có thể tái hiện từ một emulator trống bằng lệnh `emulators:exec` ở bước 6 của hướng dẫn. Kịch bản tạo hai tài khoản và một cần câu mẫu, sau đó tạo thêm một sản phẩm có tên riêng cho vòng kiểm thử. Các lần đọc sau cập nhật và sau xóa là các HTTP request độc lập.

## 6. Giới hạn đã xác định

- Tìm chuỗi con có bỏ dấu được thực hiện trong Django sau bước lọc Firestore. Với danh mục lớn hoặc từ khóa hiếm, một trang có thể cần đọc nhiều document. Kết quả hiện tại phù hợp phạm vi cửa hàng nhỏ.
- `HinhAnh` lưu URL. Việc tải ảnh lên dịch vụ lưu trữ nằm ngoài phạm vi backend này.
- Kiểm thử tích hợp đã xác minh trên Firebase Emulator. Kết nối project Firebase Cloud thực tế còn phụ thuộc vào project ID, Web API key và quyền IAM của chủ dự án. Bước 7 của hướng dẫn mô tả cách cấu hình và kiểm tra trên cloud.
