# Phân tích Phụ thuộc hàm và Chuẩn hóa Dữ liệu (1NF → 3NF)

Tài liệu phân tích dựa trên lý thuyết chuẩn hóa quan hệ (*Fundamentals of Database Systems, 7th Edition* — Elmasri & Navathe, Chương 14–15), áp dụng cho bài toán **Quản lý Mượn – Trả Sách Thư viện Đại học**.

---

## 1. Xuất phát từ biểu mẫu chưa chuẩn hóa (UNF — Unnormalized Form)

Trong thực tế quản lý thủ công, thư viện thường dùng một bảng/phiếu tổng hợp `PHIEU_MUON_THO`:

`PHIEU_MUON_THO(ma_phieu, ngay_muon, han_tra, ma_doc_gia, ho_ten_doc_gia, email_doc_gia, ma_khoa, ten_khoa, van_phong_khoa, ds_sach_muon{(ma_ban_sao, ma_vach, tinh_trang, ma_dau_sach, isbn, tieu_de, tac_gia, ma_the_loai, ten_the_loai, ma_nxb, ten_nxb, ngay_tra_thuc_te, tien_phat)})`

### Các dị thường (Anomalies) nếu giữ nguyên bảng gộp:
1. **Dư thừa dữ liệu (Redundancy):** Thông tin độc giả (`ho_ten`, `ten_khoa`), đầu sách (`tieu_de`, `tac_gia`), thể loại và nhà xuất bản bị lặp lại ở mọi phiếu mượn và mọi bản sao.
2. **Dị thường thêm (Insertion Anomaly):** Không thể thêm một đầu sách mới hoặc một độc giả mới nếu chưa phát sinh giao dịch mượn sách nào (nếu khóa chính là `(ma_phieu, ma_ban_sao)`).
3. **Dị thường sửa (Update Anomaly):** Khi một khoa đổi phòng làm việc (`van_phong_khoa`) hoặc đầu sách đổi vị trí kệ, phải sửa đồng loạt hàng trăm dòng phiếu mượn cũ; nếu sót sẽ gây mất nhất quán dữ liệu.
4. **Dị thường xóa (Deletion Anomaly):** Khi xóa phiếu mượn duy nhất của một độc giả hay một bản sao sách, toàn bộ thông tin về độc giả hoặc bản sao đó bị mất theo.

---

## 2. Chuyển sang Dạng chuẩn 1 (1NF — First Normal Form)

**Quy tắc 1NF:** Mọi thuộc tính chỉ chứa giá trị nguyên tử (atomic), không có nhóm lặp (repeating groups) hoặc thuộc tính đa trị.

Tách nhóm lặp `ds_sach_muon` ra khỏi `PHIEU_MUON_THO`, đồng thời bổ sung thông tin người lập phiếu (`nguoi_lap_id`):

- **R1 (Phiếu mượn cơ bản):** `PHIEU_MUON_1NF(ma_phieu, ngay_muon, han_tra, trang_thai_phieu, ma_doc_gia, ho_ten, email, ma_khoa, ten_khoa, van_phong, nguoi_lap_id)` — Khóa chính: `ma_phieu`.
- **R2 (Chi tiết sách mượn mở rộng):** `CHI_TIET_1NF(ma_phieu, ma_ban_sao, ma_vach, ma_dau_sach, isbn, tieu_de, tac_gia, ma_the_loai, ten_the_loai, ma_nxb, ten_nxb, ngay_tra_thuc_te, tien_phat)` — Khóa chính tổ hợp: `(ma_phieu, ma_ban_sao)`.

Cả `R1` và `R2` đều có các miền giá trị nguyên tử -> **Đạt 1NF**.

---

## 3. Chuyển sang Dạng chuẩn 2 (2NF — Second Normal Form)

**Quy tắc 2NF:** Quan hệ phải đạt **1NF** và mọi thuộc tính không khóa phải phụ thuộc hàm đầy đủ (full functional dependency) vào toàn bộ khóa chính (loại bỏ phụ thuộc bộ phận — partial dependency).

- `R1` có khóa chính đơn (`ma_phieu`) nên mặc nhiên không có phụ thuộc bộ phận -> đạt 2NF (nhưng còn phụ thuộc bắc cầu, sẽ xử lý ở 3NF).
- Xét `R2` với khóa chính tổ hợp `(ma_phieu, ma_ban_sao)`:
  - Phụ thuộc đầy đủ: `(ma_phieu, ma_ban_sao) -> ngay_tra_thuc_te, tien_phat, tinh_trang_khi_tra`.
  - **Phụ thuộc bộ phận (vi phạm 2NF):** `ma_ban_sao -> ma_vach, ma_dau_sach, isbn, tieu_de, tac_gia, ma_the_loai, ten_the_loai, ma_nxb, ten_nxb` (các thuộc tính này chỉ phụ thuộc vào `ma_ban_sao`, không phụ thuộc vào `ma_phieu`).

**Tách `R2` để đạt 2NF:**
- `CHI_TIET_MUON_TRA(ma_chi_tiet, ma_phieu, ma_ban_sao, ngay_tra_thuc_te, tien_phat, tinh_trang_khi_tra)` với `UNIQUE(ma_phieu, ma_ban_sao)` (khóa surrogate `ma_chi_tiet` giúp tham chiếu thuận tiện, giữ nguyên phụ thuộc hàm đầy đủ vào `(ma_phieu, ma_ban_sao)`).
- `BAN_SAO_MO_RONG(ma_ban_sao, ma_vach, tinh_trang, trang_thai, ngay_nhap, ma_dau_sach, isbn, tieu_de, tac_gia, ma_the_loai, ten_the_loai, ma_nxb, ten_nxb)`.

---

## 4. Chuyển sang Dạng chuẩn 3 (3NF — Third Normal Form)

**Quy tắc 3NF:** Quan hệ phải đạt **2NF** và không có thuộc tính không khóa nào phụ thuộc bắc cầu (transitive dependency) vào khóa chính.

### 4.1. Chuẩn hóa `R1` (`PHIEU_MUON_1NF`)
Các phụ thuộc hàm trong `R1`:
- `FD1: ma_phieu -> ngay_muon, han_tra, trang_thai, ghi_chu, ma_doc_gia, nguoi_lap_id`
- `FD2: ma_doc_gia -> user_id, ma_so_the, ho_ten, email, so_dien_thoai, loai_doc_gia, ma_khoa, ngay_dang_ky, trang_thai` *(phụ thuộc bắc cầu qua `ma_doc_gia`)*
- `FD3: ma_khoa -> ten_khoa, van_phong` *(phụ thuộc bắc cầu qua `ma_khoa`)*

**Tách thành 3 quan hệ 3NF:**
1. `KHOA(ma_khoa, ten_khoa, van_phong)`
2. `DOC_GIA(ma_doc_gia, user_id, ma_so_the, ho_ten, email, so_dien_thoai, loai_doc_gia, ma_khoa, ngay_dang_ky, trang_thai)`
3. `PHIEU_MUON(ma_phieu, ma_doc_gia, nguoi_lap_id, ngay_muon, han_tra, trang_thai, ghi_chu)`

### 4.2. Chuẩn hóa `BAN_SAO_MO_RONG`
Các phụ thuộc hàm:
- `FD4: ma_ban_sao -> ma_dau_sach, ma_vach, tinh_trang, trang_thai, ngay_nhap`
- `FD5: ma_dau_sach -> isbn, tieu_de, tac_gia, nam_xuat_ban, ma_the_loai, ma_nxb, ngon_ngu, ke_sach` *(bắc cầu qua `ma_dau_sach`)*
- `FD6: ma_the_loai -> ten_the_loai, mo_ta` *(bắc cầu qua `ma_the_loai`)*
- `FD7: ma_nxb -> ten_nxb, dia_chi, website` *(bắc cầu qua `ma_nxb`)*

**Tách thành 4 quan hệ 3NF:**
4. `THE_LOAI(ma_the_loai, ten_the_loai, mo_ta)`
5. `NHA_XUAT_BAN(ma_nxb, ten_nxb, dia_chi, website)`
6. `DAU_SACH(ma_dau_sach, isbn, tieu_de, tac_gia, nam_xuat_ban, ma_the_loai, ma_nxb, ngon_ngu, ke_sach)`
7. `BAN_SAO_SACH(ma_ban_sao, ma_dau_sach, ma_vach, tinh_trang, trang_thai, ngay_nhap)`

### 4.3. Kiểm tra bảo toàn thông tin và bảo toàn phụ thuộc hàm
- **Phép tách không mất thông tin (Lossless-Join Property):** Mọi phép tách đều thực hiện qua khóa ngoại trỏ về khóa chính của quan hệ được tách (ví dụ `DOC_GIA ⋈ KHOA` trên `ma_khoa`, `DAU_SACH ⋈ THE_LOAI` trên `ma_the_loai`), đảm bảo nối tự nhiên thu lại đúng quan hệ ban đầu không sinh bộ giả.
- **Bảo toàn phụ thuộc hàm (Dependency Preservation):** Tất cả `FD1..FD7` và phụ thuộc trên `CHI_TIET_MUON_TRA` đều được kiểm soát trực tiếp trên từng bảng riêng lẻ.
- **Kiểm tra BCNF:** Trong cả 8 bảng, mọi yếu tố quyết định (determinant) của các phụ thuộc hàm không tầm thường đều là siêu khóa (khóa chính hoặc khóa ứng viên như `isbn`, `ma_vach`, `ma_so_the`, `email`, `ten_khoa`, `ten_the_loai`, `ten_nxb`, `(ma_phieu, ma_ban_sao)`). Do đó lược đồ đạt **3NF và BCNF**.

---

## 5. Vấn đề Phi chuẩn hóa có chủ đích (Nếu có)

- Không lưu cột dẫn xuất `so_luong_con_lai` trong `dau_sach` hay `tong_tien_phat` trong `phieu_muon`; thay vào đó dùng truy vấn tổng hợp hoặc VIEW (`v_thong_ke_dau_sach`).
- Riêng trạng thái `trang_thai` ở `ban_sao_sach` (`CoSan` / `DangMuon` / `Mat`) và `phieu_muon` (`DangMuon` / `DaTraMotPhan` / `HoanTat` / `QuaHan`) được duy trì đồng bộ bằng transaction ở tầng nghiệp vụ (và trigger trong SQL thuần) để tối ưu truy vấn tra cứu nhanh bản sao sẵn sàng thay vì phải quét toàn bộ lịch sử `chi_tiet_muon_tra` mỗi lần tìm sách.
