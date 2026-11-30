# Thiết kế Cơ sở dữ liệu — Hệ thống Quản lý Thư viện Đại học

## 1. Phân tích nghiệp vụ

### 1.1. Tác nhân tham gia hệ thống
- **Quản trị viên (Admin / Thủ thư trưởng):** Quản lý toàn bộ danh mục nền tảng (Khoa, Thể loại, Nhà xuất bản), quản lý đầu sách, bản sao sách, tài khoản thủ thư, xem báo cáo tổng hợp và vận hành demo Chương 17.
- **Thủ thư (Librarian):** Tiếp nhận yêu cầu mượn/trả sách, lập phiếu mượn, ghi nhận trả sách và tiền phạt, tra cứu thông tin độc giả và tình trạng bản sao.
- **Độc giả (Sinh viên / Giảng viên):** Được cấp thẻ thư viện gắn với một Khoa; mượn và trả các bản sao sách vật lý theo quy định (có thể xem danh mục tra cứu công khai nếu không đăng nhập hoặc đăng nhập tài khoản độc giả để xem lịch sử mượn của mình).

### 1.2. Thực thể và thuộc tính cốt lõi
1. **KHOA (`khoa`):** `ma_khoa` (PK), `ten_khoa` (UNIQUE), `van_phong`.
2. **ĐỘC GIẢ (`doc_gia`):** `ma_doc_gia` (PK), `user_id` (FK tùy chọn -> `auth_user`), `ma_so_the` (UNIQUE), `ho_ten`, `email` (UNIQUE), `so_dien_thoai`, `loai_doc_gia` (`SinhVien` | `GiangVien`), `ma_khoa` (FK -> `khoa`), `ngay_dang_ky`, `trang_thai` (`HoatDong` | `BiKhoa`).
3. **THỂ LOẠI (`the_loai`):** `ma_the_loai` (PK), `ten_the_loai` (UNIQUE), `mo_ta`.
4. **NHÀ XUẤT BẢN (`nha_xuat_ban`):** `ma_nxb` (PK), `ten_nxb` (UNIQUE), `dia_chi`, `website`.
5. **ĐẦU SÁCH (`dau_sach`):** `ma_dau_sach` (PK), `isbn` (UNIQUE), `tieu_de`, `tac_gia`, `nam_xuat_ban`, `ma_the_loai` (FK -> `the_loai`), `ma_nxb` (FK -> `nha_xuat_ban`), `ngon_ngu`, `ke_sach`.
6. **BẢN SAO SÁCH (`ban_sao_sach`):** `ma_ban_sao` (PK), `ma_dau_sach` (FK -> `dau_sach`), `ma_vach` (UNIQUE), `tinh_trang` (`Moi` | `Tot` | `Cu` | `HuHong`), `trang_thai` (`CoSan` | `DangMuon` | `Mat`), `ngay_nhap`.
7. **PHIẾU MƯỢN (`phieu_muon`):** `ma_phieu` (PK), `ma_doc_gia` (FK -> `doc_gia`), `nguoi_lap_id` (FK -> `auth_user`), `ngay_muon`, `han_tra`, `trang_thai` (`DangMuon` | `DaTraMotPhan` | `HoanTat` | `QuaHan`), `ghi_chu`.
8. **CHI TIẾT MƯỢN TRẢ (`chi_tiet_muon_tra`):** `ma_chi_tiet` (PK), `ma_phieu` (FK -> `phieu_muon`), `ma_ban_sao` (FK -> `ban_sao_sach`), `ngay_tra_thuc_te`, `tien_phat`, `tinh_trang_khi_tra`.

> **Ghi chú thiết kế:** Số lượng bản sao hiện có của một đầu sách không lưu thành cột dư thừa mà được suy ra từ bảng `ban_sao_sach` (`COUNT(*)` với `trang_thai = 'CoSan'`) để tránh sai lệch dữ liệu (update anomaly).

### 1.3. Quy tắc nghiệp vụ và trường hợp dữ liệu bất hợp lệ cần ngăn chặn
- **BR-01:** Mỗi đầu sách có mã `isbn` duy nhất; mỗi bản sao vật lý có mã vạch `ma_vach` duy nhất; mỗi độc giả có `ma_so_the` và `email` duy nhất.
- **BR-02:** `han_tra` của phiếu mượn phải lớn hơn hoặc bằng `ngay_muon`.
- **BR-03:** Độc giả có trạng thái `BiKhoa` không được phép lập phiếu mượn mới.
- **BR-04:** Một độc giả chỉ được giữ đồng thời tối đa **5 bản sao sách** chưa trả (`ngay_tra_thuc_te IS NULL`).
- **BR-05:** Chỉ bản sao sách có trạng thái `CoSan` (và không ở tình trạng `HuHong` nặng hoặc `Mat`) mới được cho mượn. Khi lập phiếu mượn thành công, bản sao phải chuyển ngay sang `DangMuon` trong cùng một giao dịch nguyên tử (transaction).
- **BR-06:** Không cho phép một bản sao xuất hiện 2 lần trong cùng một phiếu mượn (`UNIQUE (ma_phieu, ma_ban_sao)`).
- **BR-07:** Tiền phạt (`tien_phat`) không được âm (`>= 0`). Nếu trả sau `han_tra`, hệ thống tính phạt theo số ngày trễ hạn (`5.000 VNĐ/ngày`).
- **BR-08:** Không cho phép xóa Khoa nếu còn Độc giả; không xóa Thể loại/NXB nếu còn Đầu sách; không xóa Đầu sách nếu còn Bản sao; không xóa Độc giả hoặc Bản sao nếu đã phát sinh lịch sử mượn trả (`ON DELETE RESTRICT`).

---

## 2. Sơ đồ Thực thể – Liên kết (ERD)

```mermaid
erDiagram
    KHOA ||--o{ DOC_GIA : "thuoc_ve (1..N)"
    AUTH_USER ||--o| DOC_GIA : "lien_ket_tai_khoan (0..1)"
    AUTH_USER ||--o{ PHIEU_MUON : "lap_phieu (1..N)"
    DOC_GIA ||--o{ PHIEU_MUON : "muon_sach (1..N)"
    THE_LOAI ||--o{ DAU_SACH : "phan_loai (1..N)"
    NHA_XUAT_BAN ||--o{ DAU_SACH : "xuat_ban (1..N)"
    DAU_SACH ||--|{ BAN_SAO_SACH : "co_ban_sao (1..N)"
    PHIEU_MUON ||--|{ CHI_TIET_MUON_TRA : "bao_gom (1..N)"
    BAN_SAO_SACH ||--o{ CHI_TIET_MUON_TRA : "duoc_muon_trong (0..N)"

    KHOA {
        int ma_khoa PK
        varchar ten_khoa UK
        varchar van_phong
    }
    DOC_GIA {
        int ma_doc_gia PK
        int user_id FK, UK
        varchar ma_so_the UK
        varchar ho_ten
        varchar email UK
        varchar so_dien_thoai
        varchar loai_doc_gia
        int ma_khoa FK
        date ngay_dang_ky
        varchar trang_thai
    }
    THE_LOAI {
        int ma_the_loai PK
        varchar ten_the_loai UK
        text mo_ta
    }
    NHA_XUAT_BAN {
        int ma_nxb PK
        varchar ten_nxb UK
        varchar dia_chi
        varchar website
    }
    DAU_SACH {
        int ma_dau_sach PK
        varchar isbn UK
        varchar tieu_de
        varchar tac_gia
        int nam_xuat_ban
        int ma_the_loai FK
        int ma_nxb FK
        varchar ngon_ngu
        varchar ke_sach
    }
    BAN_SAO_SACH {
        int ma_ban_sao PK
        int ma_dau_sach FK
        varchar ma_vach UK
        varchar tinh_trang
        varchar trang_thai
        date ngay_nhap
    }
    PHIEU_MUON {
        int ma_phieu PK
        int ma_doc_gia FK
        int nguoi_lap_id FK
        date ngay_muon
        date han_tra
        varchar trang_thai
        text ghi_chu
    }
    CHI_TIET_MUON_TRA {
        int ma_chi_tiet PK
        int ma_phieu FK
        int ma_ban_sao FK
        date ngay_tra_thuc_te
        decimal tien_phat
        varchar tinh_trang_khi_tra
    }
    AUTH_USER {
        int id PK
        varchar username UK
        varchar password
        boolean is_staff
    }
```

**Giải thích bản số & ràng buộc tham gia (Elmasri & Navathe, Chương 3–4):**
- `KHOA` (1) — `DOC_GIA` (N): Một khoa có thể có 0 hoặc nhiều độc giả; mỗi độc giả bắt buộc thuộc đúng 1 khoa (`ma_khoa NOT NULL`).
- `THE_LOAI` (1) — `DAU_SACH` (N) và `NHA_XUAT_BAN` (1) — `DAU_SACH` (N): Mỗi đầu sách bắt buộc thuộc 1 thể loại và 1 nhà xuất bản.
- `DAU_SACH` (1) — `BAN_SAO_SACH` (N): Mỗi bản sao vật lý bắt buộc gắn với đúng 1 đầu sách (`ma_dau_sach NOT NULL`).
- `DOC_GIA` (1) — `PHIEU_MUON` (N): Một độc giả có thể có nhiều phiếu mượn; mỗi phiếu mượn bắt buộc thuộc 1 độc giả.
- `PHIEU_MUON` (M) — `BAN_SAO_SACH` (N): Quan hệ nhiều–nhiều được tách thành thực thể kết hợp `CHI_TIET_MUON_TRA` mang thuộc tính riêng của lần mượn (`ngay_tra_thuc_te`, `tien_phat`, `tinh_trang_khi_tra`), với ràng buộc duy nhất `(ma_phieu, ma_ban_sao)`.

---

## 3. Lược đồ Quan hệ (Relational Schema)

Biểu diễn chuẩn hóa (gạch chân = Khóa chính, `*` = Khóa ngoại):

1. **KHOA** (<u>`ma_khoa`</u>, `ten_khoa`, `van_phong`)
2. **DOC_GIA** (<u>`ma_doc_gia`</u>, `user_id*`, `ma_so_the`, `ho_ten`, `email`, `so_dien_thoai`, `loai_doc_gia`, `ma_khoa*`, `ngay_dang_ky`, `trang_thai`)
3. **THE_LOAI** (<u>`ma_the_loai`</u>, `ten_the_loai`, `mo_ta`)
4. **NHA_XUAT_BAN** (<u>`ma_nxb`</u>, `ten_nxb`, `dia_chi`, `website`)
5. **DAU_SACH** (<u>`ma_dau_sach`</u>, `isbn`, `tieu_de`, `tac_gia`, `nam_xuat_ban`, `ma_the_loai*`, `ma_nxb*`, `ngon_ngu`, `ke_sach`)
6. **BAN_SAO_SACH** (<u>`ma_ban_sao`</u>, `ma_dau_sach*`, `ma_vach`, `tinh_trang`, `trang_thai`, `ngay_nhap`)
7. **PHIEU_MUON** (<u>`ma_phieu`</u>, `ma_doc_gia*`, `nguoi_lap_id*`, `ngay_muon`, `han_tra`, `trang_thai`, `ghi_chu`)
8. **CHI_TIET_MUON_TRA** (<u>`ma_chi_tiet`</u>, `ma_phieu*`, `ma_ban_sao*`, `ngay_tra_thuc_te`, `tien_phat`, `tinh_trang_khi_tra`)

---

## 4. Từ điển Dữ liệu (Data Dictionary — MySQL 8.0)

### 4.1. Bảng `khoa`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_khoa` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính định danh khoa |
| `ten_khoa` | `VARCHAR(120)` | `NOT NULL, UNIQUE` | — | Tên khoa/viện |
| `van_phong` | `VARCHAR(100)` | `NULL` | `NULL` | Phòng/tòa nhà văn phòng khoa |

### 4.2. Bảng `doc_gia`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_doc_gia` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính độc giả |
| `user_id` | `INT` | `NULL, UNIQUE, FK -> auth_user(id)` (`ON DELETE SET NULL`) | `NULL` | Tài khoản đăng nhập liên kết (nếu có) |
| `ma_so_the` | `VARCHAR(20)` | `NOT NULL, UNIQUE` | — | Mã số thẻ thư viện |
| `ho_ten` | `VARCHAR(120)` | `NOT NULL` | — | Họ và tên đầy đủ |
| `email` | `VARCHAR(150)` | `NOT NULL, UNIQUE` | — | Email liên hệ |
| `so_dien_thoai` | `VARCHAR(20)` | `NULL` | `NULL` | Số điện thoại |
| `loai_doc_gia` | `VARCHAR(20)` | `NOT NULL, CHECK (loai_doc_gia IN ('SinhVien','GiangVien'))` | `'SinhVien'` | Phân loại độc giả |
| `ma_khoa` | `INT` | `NOT NULL, FK -> khoa(ma_khoa)` (`ON DELETE RESTRICT ON UPDATE CASCADE`) | — | Khoa trực thuộc |
| `ngay_dang_ky` | `DATE` | `NOT NULL` | `(CURRENT_DATE)` | Ngày cấp thẻ |
| `trang_thai` | `VARCHAR(20)` | `NOT NULL, CHECK (trang_thai IN ('HoatDong','BiKhoa'))` | `'HoatDong'` | Trạng thái hoạt động của thẻ |

### 4.3. Bảng `the_loai`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_the_loai` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính thể loại |
| `ten_the_loai` | `VARCHAR(100)` | `NOT NULL, UNIQUE` | — | Tên thể loại sách |
| `mo_ta` | `TEXT` | `NULL` | `NULL` | Mô tả phạm vi thể loại |

### 4.4. Bảng `nha_xuat_ban`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_nxb` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính nhà xuất bản |
| `ten_nxb` | `VARCHAR(150)` | `NOT NULL, UNIQUE` | — | Tên nhà xuất bản |
| `dia_chi` | `VARCHAR(255)` | `NULL` | `NULL` | Địa chỉ trụ sở |
| `website` | `VARCHAR(200)` | `NULL` | `NULL` | Website chính thức |

### 4.5. Bảng `dau_sach`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_dau_sach` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính đầu sách |
| `isbn` | `VARCHAR(20)` | `NOT NULL, UNIQUE` | — | Mã tiêu chuẩn sách quốc tế |
| `tieu_de` | `VARCHAR(255)` | `NOT NULL` | — | Nhan đề sách |
| `tac_gia` | `VARCHAR(200)` | `NOT NULL` | — | Tác giả chính / đồng tác giả |
| `nam_xuat_ban` | `SMALLINT` | `NOT NULL, CHECK (nam_xuat_ban BETWEEN 1900 AND 2100)` | — | Năm xuất bản |
| `ma_the_loai` | `INT` | `NOT NULL, FK -> the_loai(ma_the_loai)` (`ON DELETE RESTRICT ON UPDATE CASCADE`) | — | Thể loại |
| `ma_nxb` | `INT` | `NOT NULL, FK -> nha_xuat_ban(ma_nxb)` (`ON DELETE RESTRICT ON UPDATE CASCADE`) | — | Nhà xuất bản |
| `ngon_ngu` | `VARCHAR(50)` | `NOT NULL` | `'Tieng Viet'` | Ngôn ngữ xuất bản |
| `ke_sach` | `VARCHAR(30)` | `NOT NULL` | `'A1-01'` | Vị trí giá/kệ lưu trữ |

### 4.6. Bảng `ban_sao_sach`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_ban_sao` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính bản sao vật lý |
| `ma_dau_sach` | `INT` | `NOT NULL, FK -> dau_sach(ma_dau_sach)` (`ON DELETE RESTRICT ON UPDATE CASCADE`) | — | Đầu sách tương ứng |
| `ma_vach` | `VARCHAR(30)` | `NOT NULL, UNIQUE` | — | Mã vạch dán trên từng quyển sách |
| `tinh_trang` | `VARCHAR(20)` | `NOT NULL, CHECK (tinh_trang IN ('Moi','Tot','Cu','HuHong'))` | `'Moi'` | Tình trạng vật lý |
| `trang_thai` | `VARCHAR(20)` | `NOT NULL, CHECK (trang_thai IN ('CoSan','DangMuon','Mat'))` | `'CoSan'` | Trạng thái lưu thông |
| `ngay_nhap` | `DATE` | `NOT NULL` | `(CURRENT_DATE)` | Ngày nhập kho thư viện |

### 4.7. Bảng `phieu_muon`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_phieu` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính phiếu mượn |
| `ma_doc_gia` | `INT` | `NOT NULL, FK -> doc_gia(ma_doc_gia)` (`ON DELETE RESTRICT ON UPDATE CASCADE`) | — | Độc giả mượn |
| `nguoi_lap_id` | `INT` | `NULL, FK -> auth_user(id)` (`ON DELETE SET NULL`) | `NULL` | Thủ thư lập phiếu |
| `ngay_muon` | `DATE` | `NOT NULL` | `(CURRENT_DATE)` | Ngày mượn |
| `han_tra` | `DATE` | `NOT NULL, CHECK (han_tra >= ngay_muon)` | — | Hạn trả quy định |
| `trang_thai` | `VARCHAR(20)` | `NOT NULL, CHECK (trang_thai IN ('DangMuon','DaTraMotPhan','HoanTat','QuaHan'))` | `'DangMuon'` | Trạng thái tổng thể của phiếu |
| `ghi_chu` | `TEXT` | `NULL` | `NULL` | Ghi chú thêm |

### 4.8. Bảng `chi_tiet_muon_tra`
| Cột | Kiểu dữ liệu (MySQL) | Ràng buộc | Mặc định | Ý nghĩa |
|---|---|---|---|---|
| `ma_chi_tiet` | `INT AUTO_INCREMENT` | `PRIMARY KEY` | Tự tăng | Khóa chính dòng chi tiết |
| `ma_phieu` | `INT` | `NOT NULL, FK -> phieu_muon(ma_phieu)` (`ON DELETE CASCADE ON UPDATE CASCADE`) | — | Phiếu mượn |
| `ma_ban_sao` | `INT` | `NOT NULL, FK -> ban_sao_sach(ma_ban_sao)` (`ON DELETE RESTRICT ON UPDATE CASCADE`) | — | Bản sao được mượn |
| `ngay_tra_thuc_te` | `DATE` | `NULL` | `NULL` | Ngày độc giả trả cuốn sách này (`NULL` = chưa trả) |
| `tien_phat` | `DECIMAL(10,2)` | `NOT NULL, CHECK (tien_phat >= 0)` | `0.00` | Tiền phạt phát sinh (VNĐ) |
| `tinh_trang_khi_tra` | `VARCHAR(50)` | `NULL` | `NULL` | Ghi nhận tình trạng lúc trả |
| — | `UNIQUE (ma_phieu, ma_ban_sao)` | Ràng buộc cặp duy nhất | — | Ngăn mượn trùng cùng 1 bản sao trong 1 phiếu |
