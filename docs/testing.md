# Báo cáo Kết quả Kiểm thử (Testing Report)

Ngày kiểm thử: 2026-11-27  
Môi trường đã thực thi: Windows 11, Python 3.15.2, Django 6.1.3, SQLite3 (chế độ dự phòng cục bộ do dịch vụ `MySQL80` trên máy yêu cầu mật khẩu `root` chưa cấu hình trong `.env`).

---

## 1. Tóm tắt Lệnh đã chạy

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_data
.\.venv\Scripts\python.exe manage.py test library -v 2
```

- `manage.py check`: `System check identified no issues (0 silenced).` — **PASS**
- `manage.py migrate`: Khởi tạo thành công toàn bộ bảng Django và 8 bảng nghiệp vụ `library.0001_initial`. — **PASS**
- `manage.py seed_data`: Seed thành công `2008` đầu sách, `10` bản sao, `5` độc giả (idempotent). — **PASS**
- `manage.py test library -v 2`: `Ran 12 tests — OK`. — **PASS**

---

## 2. Chi tiết Kiểm thử Cơ sở dữ liệu (Database Tests)

| Hạng mục kiểm thử | Trường hợp / Lệnh | Kết quả | Ghi chú |
|---|---|---|---|
| Tạo DB từ trạng thái trống & chạy migrations | `manage.py migrate` | **PASS** | Chạy trên SQLite3 |
| Seed dữ liệu & kiểm tra idempotent | `test_seed_is_idempotent_and_passwords_hashed` | **PASS** | Chạy `seed_data` 2 lần không tạo bản ghi trùng |
| Kiểm tra Primary Key & Unique Constraints | `test_unique_constraints` (`isbn`, `ma_vach`) | **PASS** | Ném `IntegrityError` khi trùng |
| Kiểm tra CHECK Constraints | `test_check_constraints` (`nam_xuat_ban=1800`, `han_tra < ngay_muon`) | **PASS** | Ném `IntegrityError` khi vi phạm miền giá trị |
| Kiểm tra Foreign Key `ON DELETE RESTRICT` (`PROTECT`) | `test_foreign_key_protect_on_delete` | **PASS** | Chặn xóa `Khoa` / `DauSach` đang có tham chiếu |
| Kiểm tra Transaction rollback khi bản sao bận | `test_atomic_loan_creation_and_rollback_when_copy_unavailable` | **PASS** | Không tạo `PhieuMuon`, `copy1` giữ nguyên `CoSan` |
| Kiểm tra quy tắc khóa thẻ & giới hạn 5 cuốn | `test_locked_member_cannot_borrow`, `test_max_5_books_limit` | **PASS** | Ném `LibraryBusinessError` và rollback |
| Kiểm tra trả sách & tính tiền phạt trễ 3 ngày | `test_borrow_and_late_return_fine_calculation` | **PASS** | Phạt `15000.00`, bản sao về `CoSan`, phiếu `HoanTat` |
| Thực thi trực tiếp file `sql/01..05_mysql.sql` trên MySQL 8.0 | `mysql -u root -p < sql/01_schema_mysql.sql` | **NOT RUN** | Dịch vụ `MySQL80` trả về `ERROR 1045` (thiếu mật khẩu `root` trong môi trường phiên làm việc) |

---

## 3. Chi tiết Kiểm thử Ứng dụng & Chương 17 (Application Tests)

| Hạng mục kiểm thử | Kết quả | Chi chú thực tế |
|---|---|---|
| Kiểm tra mã trạng thái HTTP 10 tuyến chính (`/dashboard/`, `/books/`, `/books/1/`, `/members/`, `/loans/`, `/loans/create/`, `/loans/1/`, `/catalog/`, `/reports/`, `/chapter17/`) | **PASS** | Tất cả trả về HTTP `200` khi đăng nhập `thuthu_demo` |
| CRUD Đầu sách, Bản sao, tìm kiếm từ khóa & trả về `404` khi ID không tồn tại | **PASS** | `test_staff_crud_search_and_loan_flow` |
| Lập phiếu mượn qua form web (`/loans/create/`) | **PASS** | Cập nhật trạng thái `BanSaoSach` thành `DangMuon` |
| Bộ tính toán Chương 17 (đối chiếu Ví dụ 6 tr. 624: `B=512, P=6, V=9, Pr=7`) | **PASS** | `p_bplus_internal = 34`, `p_bplus_leaf = 31`, `p_btree = 24` |
| Thực nghiệm `EXPLAIN QUERY PLAN` trên `2008` đầu sách tại `/chapter17/` | **PASS** | Indexed search (`0.124 ms`, `SEARCH ... USING INDEX idx_dau_sach_tac_gia`) vs Function scan (`0.206 ms`, `SCAN dau_sach`) vs Composite index (`0.161 ms`, `idx_dau_sach_tl_nam`) |

---

## 4. Chi tiết Kiểm thử Bảo mật & GitHub (Security & Public Clone Tests)

| Hạng mục kiểm thử | Kết quả | Ghi chú |
|---|---|---|
| Truy cập ẩn danh vào `/dashboard/` bị chặn | **PASS** | Redirect `302` tới `/accounts/login/` |
| Tài khoản Độc giả (`is_staff=False`) bị chặn khỏi chức năng Thủ thư | **PASS** | `/members/` trả về `403 Forbidden`; `/my-loans/` trả về `200` |
| Mật khẩu không lưu văn bản thuần | **PASS** | `staff.password != 'DemoAdmin@2026'` và `check_password` trả về `True` |
| Chống trả sách chéo phiếu (IDOR) & kiểm tra toàn vẹn biểu mẫu (`nam_xuat_ban`, `copy_edit` đang mượn, `catalog_manage` ID lỗi, lọc quá hạn động, trang 403 chuẩn) | **PASS** | `test_security_and_validation_fixes` |
| Kiểm tra không có `.env`, secret hoặc thông tin cá nhân thật trong cây thư mục chuẩn bị commit | **PASS** | Chỉ có `.env.example`, `.gitignore` đã loại trừ `.env`, `.venv/`, `db.sqlite3` |
| Đẩy GitHub Public & kiểm thử clone từ tài khoản phụ | **NOT RUN** | Chờ người dùng xác nhận thao tác công khai GitHub và kiểm thử từ tài khoản phụ |
