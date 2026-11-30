# Phân tích Yêu cầu Đồ án Cuối kỳ Môn Cơ sở dữ liệu

## 1. Bối cảnh và Nguồn yêu cầu

Tài liệu phân tích dựa trên thứ tự ưu tiên:
1. Yêu cầu trực tiếp của giảng viên trong [yeu_cau_do_an_co_so_du_lieu.md](../yeu_cau_do_an_co_so_du_lieu.md):
   - **Phần 1 — Thiết kế và triển khai cơ sở dữ liệu:** Chọn một chủ đề thực tế, vẽ sơ đồ ERD, chuyển sang mô hình quan hệ, triển khai trên hệ quản trị CSDL, thêm dữ liệu, truy vấn dữ liệu và chuẩn hóa mô hình quan hệ.
   - **Phần 2 — Tìm hiểu chương trong tài liệu tham khảo:** Nghiên cứu **Chương 17 — Indexing Structures for Files and Physical Database Design** (*Fundamentals of Database Systems, 7th Edition*, Elmasri & Navathe), viết báo cáo, chuẩn bị nội dung trình bày slide và thực hiện demo.
2. Yêu cầu triển khai của nhóm/người dùng:
   - Chủ đề Phần 1: **Hệ thống Quản lý Thư viện Đại học** (nghiệp vụ quản lý đầu sách, bản sao vật lý, độc giả, phiếu mượn – trả và tính tiền phạt).
   - Kiến trúc ứng dụng web: **Python Django + Django Templates + Bootstrap**, kết nối **MySQL 8.0** (hỗ trợ cấu hình dự phòng SQLite khi môi trường kiểm thử chưa cung cấp thông tin xác thực MySQL cục bộ, kèm đầy đủ script SQL chuẩn MySQL 8.0).

---

## 2. Bảng Phân tích Yêu cầu

| Mã YC | Nội dung yêu cầu | Phân loại | Mức độ ưu tiên | Chức năng / Thành phần đáp ứng | Phương pháp kiểm thử | Trạng thái |
|---|---|---|---|---|---|---|
| **REQ-01** | Phân tích nghiệp vụ và vẽ sơ đồ ERD đầy đủ thực thể, thuộc tính, khóa chính, bản số (cardinality) và ràng buộc tham gia | Bắt buộc (Phần 1) | Cao | Tài liệu `docs/erd.md` (Mermaid ERD + mô tả nghiệp vụ) | Đối chiếu chéo với lược đồ quan hệ và các quy tắc nghiệp vụ | Hoàn thành |
| **REQ-02** | Chuyển ERD sang lược đồ quan hệ, xây dựng Data Dictionary với PK, FK, UNIQUE, NOT NULL, CHECK, DEFAULT, ON DELETE/ON UPDATE | Bắt buộc (Phần 1) | Cao | Tài liệu `docs/erd.md` và `sql/01_schema_mysql.sql`, `library/models.py` | Kiểm tra DDL thực thi, chạy migrations và test ràng buộc CSDL | Hoàn thành |
| **REQ-03** | Phân tích phụ thuộc hàm và chuẩn hóa lược đồ quan hệ từ 1NF đến 3NF, giải thích các dị thường (insertion, update, deletion) | Bắt buộc (Phần 1) | Cao | Tài liệu `docs/normalization.md` | Kiểm tra tính đúng đắn của các phụ thuộc hàm và dạng chuẩn 3NF | Hoàn thành |
| **REQ-04** | Xây dựng script SQL hoàn chỉnh: DDL, DML seed dữ liệu, SELECT, JOIN, GROUP BY/HAVING, Aggregate, Subquery, View, Index, Trigger, Transaction | Bắt buộc (Phần 1) | Cao | Thư mục `sql/` (`01` đến `05`) và dịch vụ trong `library/services.py` | Chạy kiểm thử truy vấn thực tế và đối chiếu cú pháp MySQL 8.0 | Hoàn thành (SQLite verified; MySQL script chờ xác thực DB cục bộ) |
| **REQ-05** | Quản lý danh mục nền tảng và Đầu sách / Bản sao sách (CRUD, tìm kiếm, lọc theo thể loại, NXB, trạng thái bản sao) | Bắt buộc (Phần 1) | Cao | Các trang quản lý Sách, Bản sao, Thể loại, NXB, Khoa (`library/views.py`) | Test CRUD hợp lệ/không hợp lệ, lọc và kiểm tra ràng buộc UNIQUE ISBN/mã vạch | Hoàn thành |
| **REQ-06** | Quản lý Độc giả (Sinh viên / Giảng viên, trạng thái Hoạt động / Bị khóa, tìm kiếm, lọc theo khoa) | Bắt buộc (Phần 1) | Cao | Trang quản lý Độc giả (`member_list`, `member_create`, `member_edit`) | Test tạo/sửa độc giả, kiểm tra email/mã thẻ duy nhất, chặn xóa khi còn phiếu mượn | Hoàn thành |
| **REQ-07** | Nghiệp vụ Mượn – Trả sách đảm bảo tính nguyên tử (Transaction ACID): kiểm tra thẻ hoạt động, giới hạn tối đa 5 cuốn đang mượn, bản sao sẵn sàng, tính phạt trễ hạn khi trả | Bắt buộc (Phần 1) | Cao | `services.create_loan_transaction()`, `services.return_book_item()` và giao diện Phiếu mượn | Test transaction thành công, rollback khi bản sao không sẵn sàng hoặc vượt hạn mức 5 cuốn, test tính phạt | Hoàn thành |
| **REQ-08** | Báo cáo & truy vấn tổng hợp có ý nghĩa từ CSDL thật (sách đang mượn/quá hạn, top đầu sách mượn nhiều, thống kê theo thể loại/khoa, tiền phạt) | Bắt buộc (Phần 1) | Trung bình | Trang Báo cáo (`reports`) và Dashboard (`dashboard`) | Kiểm tra kết quả tổng hợp khớp dữ liệu seed thực tế | Hoàn thành |
| **REQ-09** | Xác thực và phân quyền người dùng (Thủ thư / Quản trị viên đăng nhập mới được thao tác dữ liệu; mật khẩu băm an toàn) | Bắt buộc (An toàn) | Cao | Django Auth (`@login_required`, `staff_required`) | Test truy cập ẩn danh bị chuyển hướng login, test tài khoản thường nhận 403 Forbidden | Hoàn thành |
| **REQ-10** | Nghiên cứu và viết báo cáo học thuật + nội dung slide Chương 17 (*Indexing Structures for Files and Physical Database Design*) | Bắt buộc (Phần 2) | Cao | Tài liệu `docs/chapter17_report.md` | Đối chiếu từng mục 17.1–17.8 và công thức với file PDF Chương 17 | Hoàn thành |
| **REQ-11** | Xây dựng module Demo Chương 17 trên web: (a) Bộ tính toán block accesses theo công thức 17.1–17.3; (b) Chạy `EXPLAIN` & đo thời gian thực tế giữa truy vấn có Index (Primary, Secondary, Composite) và Full Table Scan trên dữ liệu lớn | Bắt buộc (Phần 2) | Cao | Trang `chapter17_demo` + `services.py` + `sql/05_chapter17_indexing_demo_mysql.sql` | Chạy benchmark thực tế trên DB với 2.008 bản ghi và kiểm tra `EXPLAIN` | Hoàn thành |
| **REQ-12** | Bộ dữ liệu mẫu có thể chạy lại an toàn (idempotent seed), tài liệu README đầy đủ 15 mục, không lộ bí mật/mật khẩu thật, sẵn sàng đẩy GitHub Public | Bắt buộc (Nộp bài) | Cao | `seed_data` command, `.gitignore`, `.env.example`, `README.md`, `docs/testing.md` | Kiểm tra không có secret, chạy lại từ môi trường sạch, chạy toàn bộ test suite | Hoàn thành phần local (chờ xác nhận đẩy GitHub Public & kiểm thử tài khoản phụ) |

---

## 3. Phạm vi loại trừ (Không triển khai để tránh dư thừa)

- Không xây dựng microservice, API REST tách rời SPA, Redis hay hàng đợi tin nhắn.
- Không tích hợp cổng thanh toán trực tuyến hoặc gửi email/SMS thật ra bên ngoài.
- Không đưa toàn bộ file PDF giáo trình gốc hay thông tin cá nhân thật lên repository công khai.
