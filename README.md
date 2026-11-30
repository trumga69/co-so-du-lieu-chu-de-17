# Đồ án Cuối kỳ Môn Cơ sở dữ liệu — Hệ thống Quản lý Thư viện Đại học & Minh họa Chương 17

## 1. Tên đề tài
- **Phần 1 (Thiết kế và triển khai CSDL):** Xây dựng **Hệ thống Quản lý Thư viện Đại học** (Quản lý đầu sách, bản sao vật lý, độc giả, mượn – trả sách và tính tiền phạt).
- **Phần 2 (Nghiên cứu chương trong giáo trình):** **Chương 17 — Indexing Structures for Files and Physical Database Design** (*Fundamentals of Database Systems, 7th Edition*, Ramez Elmasri & Shamkant B. Navathe).

## 2. Giới thiệu và Mục tiêu
Đồ án kết hợp thiết kế cơ sở dữ liệu quan hệ chuẩn 3NF/BCNF với ứng dụng web phục vụ nghiệp vụ mượn – trả sách thực tế, đồng thời tích hợp công cụ tính toán và thực nghiệm chỉ mục (B+-Tree, Composite Index, Index Tuning, `EXPLAIN`) trực tiếp trên dữ liệu thật nhằm minh họa các nguyên lý thiết kế vật lý của Chương 17.

## 3. Thành viên nhóm
- Thành viên 1: Lê Nguyên Bảo MSSV: N25DCAT069 (Nhóm Trưởng)
- Thành viên 2: Nguyễn Hồng Anh MSSV: N25DCAT065
- Thành viên 3: Nguyễn Mạnh Duy MSSV: N25DCAT074
- Thành viên 4: Phạm Phương Huy MSSV: N25DCAT081

| Thành viên | Phụ trách |
| --- | --- |
|  Lê Nguyên Bảo | Backend Django, CSDL 8 bảng, Transaction mượn/trả, Seed data, quản lý GitHub |
|  Nguyễn Hồng Anh | Báo cáo Chương 17 (B+-Tree, Index...), ERD, Chuẩn hóa, Slide thuyết trình |
|  Nguyễn Mạnh Duy | Giao diện HTML/CSS, Demo B+-Tree tương tác, Dashboard |
|  Phạm Phương Huy | SQL nâng cao, Views/Triggers, Kiểm thử, Tài liệu testing |
 
## 4. Công nghệ sử dụng
- **Hệ quản trị CSDL chính:** MySQL 8.0 (`ENGINE=InnoDB`, `utf8mb4`), hỗ trợ chế độ dự phòng SQLite3 (`DB_ENGINE=sqlite`) khi chạy thử nhanh không cần cấu hình MySQL.
- **Backend:** Python 3.12+ / Django 6.1, kết nối MySQL qua `PyMySQL`.
- **Frontend:** Django Templates + Custom Editorial Design System (CSS Design Tokens, hỗ trợ chế độ Sáng/Tối, responsive sidebar, trình mô phỏng B+-Tree tương tác) + Bootstrap 5 Grid.
- **Kiểm thử:** Django Test Framework (`manage.py test`).

## 5. Các chức năng chính
- **Tra cứu & Quản lý Đầu sách / Bản sao sách:** Tìm kiếm theo nhan đề, tác giả, ISBN; lọc theo thể loại, NXB, trạng thái còn sẵn; CRUD đầu sách và bản sao vật lý (`CoSan`, `DangMuon`, `Mat`).
- **Quản lý Danh mục & Độc giả:** CRUD Khoa, Thể loại, Nhà xuất bản, Độc giả (Sinh viên/Giảng viên, trạng thái thẻ `HoatDong` / `BiKhoa`).
- **Nghiệp vụ Mượn – Trả (Transaction ACID):**
  - Kiểm tra thẻ hoạt động, hạn mức tối đa 5 cuốn đang giữ, bản sao ở trạng thái `CoSan`.
  - Lập phiếu mượn nguyên tử (`transaction.atomic()` + `SELECT ... FOR UPDATE`).
  - Ghi nhận trả sách từng quyển, tự động tính phạt trễ hạn (`5.000 VNĐ/ngày`) và khôi phục trạng thái bản sao.
- **Báo cáo thống kê:** Thống kê theo thể loại, khoa, top đầu sách mượn nhiều, danh sách sách quá hạn.
- **Phân quyền:** Thủ thư/Quản trị viên (`is_staff=True`) quản trị nghiệp vụ; Độc giả xem danh mục và lịch sử mượn của chính mình (`/my-loans/`).
- **Demo Chương 17 (`/chapter17/`):** Bộ tính toán Block Accesses (Primary, Secondary, Multilevel, B-Tree, B+-Tree) kèm biểu đồ thang logarit, trình mô phỏng cây B+-Tree tương tác (Insert / Search / Range Scan) và chạy `EXPLAIN` trực tiếp trên >2.000 bản ghi.

## 6. Cấu trúc thư mục
```text
├── docs/
│   ├── requirements.md        # Bảng phân tích yêu cầu (Phần 1 & Phần 2)
│   ├── erd.md                 # Phân tích nghiệp vụ, ERD (Mermaid), Lược đồ quan hệ, Data Dictionary
│   ├── normalization.md       # Phân tích phụ thuộc hàm & chuẩn hóa 1NF -> 3NF
│   ├── chapter17_report.md    # Báo cáo học thuật Chương 17, dàn ý slide & câu hỏi bảo vệ
│   └── testing.md             # Kết quả kiểm thử DB, Ứng dụng và Bảo mật
├── sql/
│   ├── 01_schema_mysql.sql    # DDL MySQL 8.0 (8 bảng, PK, FK, UNIQUE, CHECK, Indexes)
│   ├── 02_seed_mysql.sql      # Dữ liệu mẫu SQL thuần
│   ├── 03_queries_mysql.sql   # Truy vấn JOIN, GROUP BY/HAVING, Subquery, Transaction
│   ├── 04_views_triggers_mysql.sql
│   └── 05_chapter17_indexing_demo_mysql.sql
├── library_project/           # Cấu hình dự án Django
├── library/                   # Models, Forms, Services, Views, Template Tags, Seed command, Tests
├── static/                    # Design System CSS (Light/Dark), JS tương tác & mô phỏng B+-Tree
├── templates/                 # Giao diện học thuật tiếng Việt (Editorial Library UI)
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## 7. Thiết kế Cơ sở dữ liệu và ERD
- Hệ thống gồm 8 bảng nghiệp vụ chuẩn 3NF/BCNF: `khoa`, `doc_gia`, `the_loai`, `nha_xuat_ban`, `dau_sach`, `ban_sao_sach`, `phieu_muon`, `chi_tiet_muon_tra` (liên kết với `auth_user` của Django cho xác thực).
- Xem chi tiết sơ đồ ERD (Mermaid), lược đồ quan hệ và Data Dictionary tại [docs/erd.md](docs/erd.md).
- Xem phân tích chuẩn hóa 1NF → 3NF tại [docs/normalization.md](docs/normalization.md).

## 8. Yêu cầu môi trường
- Python 3.11+ (đã kiểm thử trên Python 3.15).
- MySQL Server 8.0+ (hoặc chạy ở chế độ SQLite3 có sẵn trong Python).
- Trình duyệt web hiện đại (Chrome / Edge / Firefox).

## 9. Hướng dẫn cài đặt từ đầu
```powershell
git clone <https://github.com/trumga69/co-so-du-lieu-chu-de-17>
cd "Cơ Sở Dữ Liệu Chủ đề 17"

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
*(Trên Linux/macOS dùng `source .venv/bin/activate`.)*

## 10. Hướng dẫn cấu hình Database
Sao chép `.env.example` thành `.env`:
```powershell
Copy-Item .env.example .env
```
- **Chạy với MySQL 8.0 (Khuyến nghị):**
  1. Tạo database trong MySQL:
     ```sql
     CREATE DATABASE library_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
     ```
  2. Điền `DB_ENGINE=mysql`, `DB_NAME=library_db`, `DB_USER`, `DB_PASSWORD`, `DB_HOST=127.0.0.1`, `DB_PORT=3306` trong file `.env`.
  3. *(Tùy chọn)* Có thể chạy trực tiếp các file trong thư mục `sql/` trên MySQL Workbench hoặc `mysql` CLI để kiểm thử SQL thuần.
- **Chạy nhanh bằng SQLite3 (Dự phòng không cần cài MySQL):**
  Đặt `DB_ENGINE=sqlite` trong `.env` (hoặc không tạo `.env`, hệ thống mặc định dùng `sqlite`).

## 11. Hướng dẫn chạy Migration và Seed dữ liệu
```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_data
```
Lệnh `seed_data` có thể chạy lặp lại an toàn (idempotent), khởi tạo dữ liệu mẫu thư viện cùng 2.000 đầu sách thử nghiệm phục vụ demo chỉ mục Chương 17.

## 12. Hướng dẫn chạy ứng dụng
```powershell
.\.venv\Scripts\python.exe manage.py runserver
```
Truy cập trình duyệt tại `http://127.0.0.1:8000/`.

## 13. Hướng dẫn chạy kiểm thử
```powershell
.\.venv\Scripts\python.exe manage.py test library -v 2
```

## 14. Cách tạo tài khoản Demo
Lệnh `.\.venv\Scripts\python.exe manage.py seed_data` tự động tạo 2 tài khoản phục vụ kiểm thử cục bộ (mật khẩu có thể cấu hình qua biến môi trường `DEMO_ADMIN_PASSWORD` và `DEMO_MEMBER_PASSWORD`):
- **Thủ thư / Quản trị (`is_staff=True`):** tên đăng nhập `thuthu_demo` (mật khẩu mặc định khi chưa đặt env: `DemoAdmin@2026`).
- **Độc giả (`is_staff=False`):** tên đăng nhập `sinhvien_demo` (mật khẩu mặc định khi chưa đặt env: `DemoMember@2026`).

> **Lưu ý bảo mật:** Không sử dụng mật khẩu mặc định này trong môi trường triển khai thật. Luôn đổi mật khẩu và khóa bí mật `DJANGO_SECRET_KEY` trong `.env`.

## 15. Các hạn chế đã biết
- Chưa kết nối gửi email nhắc hạn trả thật qua SMTP (chỉ hiển thị cảnh báo quá hạn trên giao diện báo cáo).
- Các file `sql/04_views_triggers_mysql.sql` và `sql/05_chapter17_indexing_demo_mysql.sql` sử dụng cú pháp riêng của MySQL 8.0; nếu chạy ở chế độ dự phòng SQLite, ứng dụng vẫn chạy đầy đủ bằng Django ORM/SQLite `EXPLAIN QUERY PLAN` nhưng không tạo trigger MySQL trên SQLite.
- Trong môi trường phát triển hiện tại, kết nối `MySQL80` cục bộ yêu cầu mật khẩu `root` chưa được cấu hình sẵn trong `.env`, nên bộ kiểm thử tự động đã được xác minh trên SQLite3; cần chạy lại `migrate` + `test` trên MySQL 8.0 sau khi điền thông tin đăng nhập MySQL vào `.env`.
