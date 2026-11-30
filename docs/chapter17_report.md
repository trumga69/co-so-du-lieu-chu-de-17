# Báo cáo Chuyên đề Phần 2: Chương 17 — Cấu trúc Chỉ mục cho Tệp và Thiết kế Cơ sở dữ liệu Vật lý

**Tài liệu tham khảo chính:** Ramez Elmasri & Shamkant B. Navathe, *Fundamentals of Database Systems (7th Edition)* — **Chapter 17: Indexing Structures for Files and Physical Database Design** (tr. 601–652 trong sách / tr. 1–52 trong tài liệu `Chapter_17_Indexing_Structures_and_Physical_Database_Design.pdf`).

---

## 1. Tóm tắt Nội dung Học thuật Chương 17

### 1.1. Các loại chỉ mục đơn cấp có thứ tự (Section 17.1)
Chỉ mục (Index) là cấu trúc truy cập phụ trợ trên đĩa giúp tăng tốc truy xuất bản ghi mà không làm thay đổi vị trí vật lý của tệp dữ liệu chính. Mỗi mục chỉ mục có dạng `<K(i), P(i)>`:

1. **Primary Index (Chỉ mục chính — 17.1.1):**
   - Xây dựng trên **trường khóa có thứ tự vật lý** (ordering key field) của tệp dữ liệu.
   - Là **chỉ mục thưa (nondense / sparse index)**: chỉ lưu 1 mục cho mỗi block dữ liệu, chứa giá trị khóa của bản ghi đầu tiên trong block (*block anchor*) và con trỏ tới block đó.
   - Số block truy cập khi tìm kiếm nhị phân: $\lceil \log_2(b_i) \rceil + 1$ (nhanh hơn nhiều so với $\lceil \log_2(b) \rceil$ trên tệp dữ liệu gốc vì $b_i \ll b$).
   - Nhược điểm: chèn/xóa bản ghi có thể làm dịch chuyển bản ghi và đổi *block anchor*.

2. **Clustering Index (Chỉ mục gom cụm — 17.1.2):**
   - Xây dựng trên **trường không phải khóa có thứ tự vật lý** (clustering field — các bản ghi cùng giá trị nằm kề nhau theo block).
   - Lưu 1 mục cho mỗi **giá trị phân biệt** của trường gom cụm và trỏ tới block đầu tiên chứa giá trị đó (cũng là chỉ mục thưa).
   - Một tệp dữ liệu chỉ có thể sắp xếp vật lý theo tối đa **1 trường**, nên chỉ có thể có tối đa 1 Primary Index **hoặc** 1 Clustering Index.

3. **Secondary Index (Chỉ mục phụ — 17.1.3):**
   - Xây dựng trên trường **không sắp xếp vật lý** (có thể là khóa phụ `UNIQUE` hoặc trường không phải khóa).
   - Là **chỉ mục dày (dense index)**: có 1 mục cho mỗi bản ghi (hoặc thông qua lớp con trỏ gián tiếp khi trường không duy nhất — Option 3).
   - Một tệp có thể có **nhiều Secondary Index** khác nhau để phục vụ đa dạng truy vấn.

### 1.2. Chỉ mục đa cấp (Multilevel Indexes — Section 17.2)
- Coi tệp chỉ mục mức 1 như một tệp dữ liệu đã sắp xếp và dựng tiếp chỉ mục chính cho nó (mức 2, mức 3, ...), lặp lại cho tới khi mức trên cùng nằm gọn trong **1 block**.
- Hệ số phân nhánh (fan-out): $fo = bfr_i = \lfloor B / (V + P) \rfloor$.
- Số mức của cây chỉ mục: $t = \lceil \log_{fo}(r_1) \rceil$. Số block truy cập giảm từ $\lceil \log_2(b_1) \rceil + 1$ xuống còn $t + 1$.
- Ví dụ kinh điển: **ISAM** (Indexed Sequential Access Method) dựa trên cấu trúc cylinder/track.

### 1.3. Chỉ mục đa cấp động bằng B-Tree và B+-Tree (Section 17.3)
- Giải quyết nhược điểm tràn dữ liệu khi chèn/xóa ở chỉ mục tĩnh bằng cấu trúc cây cân bằng động (tất cả nút lá nằm cùng một mức; độ lấp đầy trung bình ổn định khoảng **69%**).
- **B-Tree bậc $p$ (17.3.1):**
  - Mỗi nút chứa cả khóa $K_i$, con trỏ cây $P_i$ và con trỏ dữ liệu $Pr_i$:
    $$(p \cdot P) + ((p - 1) \cdot (V + P_r)) \le B$$
- **B+-Tree bậc $p$ và $p_{\text{leaf}}$ (17.3.2):**
  - **Nút trong (internal node)** chỉ chứa khóa tìm kiếm và con trỏ cây $P_i$ (không chứa $Pr_i$) nên hệ số phân nhánh $p$ lớn hơn B-Tree:
    $$(p \cdot P) + ((p - 1) \cdot V) \le B$$
  - **Nút lá (leaf node)** chứa cặp $\langle K_i, Pr_i \rangle$ và con trỏ $P_{\text{next}}$ nối danh sách liên kết giữa các lá:
    $$(p_{\text{leaf}} \cdot (P_r + V)) + P \le B$$
  - **Ưu điểm vượt trội của B+-Tree:** Cây thấp hơn (ít I/O đĩa hơn) và hỗ trợ rất tốt **truy vấn khoảng (range query)** nhờ duyệt tuần tự theo $P_{\text{next}}$ ở tầng lá. Đây là cấu trúc mặc định trong MySQL InnoDB, PostgreSQL và Oracle.

### 1.4. Chỉ mục đa khóa, Hash, Bitmap, Function-Based và Vấn đề Thiết kế Vật lý (Sections 17.4–17.7)
- **Chỉ mục đa thuộc tính (17.4):** Composite Index `(A, B)` hỗ trợ lọc theo tiền tố trái `A` hoặc `(A, B)`; Partitioned Hashing; Grid Files.
- **Hash Index (17.5.1):** Rất nhanh với so sánh bằng (`=`), nhưng **không hỗ trợ truy vấn khoảng** (`>`, `<`, `BETWEEN`).
- **Bitmap Index (17.5.2):** Hiệu quả với cột có ít giá trị phân biệt (low cardinality) và truy vấn kết hợp `AND`/`OR` trong kho dữ liệu.
- **Function-Based Index (17.5.3):** Tạo chỉ mục trên biểu thức/hàm; nếu viết `WHERE LEFT(tac_gia, 5) = ...` trên cột không có function index, DBMS phải quét toàn bảng.
- **Logical vs Physical Index (17.6.1) & Tuning Indexes (17.6.3):** Đánh giá lại khi xuất hiện truy vấn chậm, bảng tăng kích thước hoặc thao tác ghi nhiều khiến chi phí cập nhật index vượt lợi ích đọc.
- **Thiết kế CSDL vật lý trong RDBMS (17.7):** Cân nhắc *job mix* (quy tắc 80–20), độ chọn lọc (selectivity), quyết định chọn Clustered vs Non-clustered index và cân bằng hiệu năng đọc/ghi.

---

## 2. Áp dụng Chương 17 vào Dự án Quản lý Thư viện (MySQL 8.0 InnoDB)

| Khái niệm Chương 17 | Hiện thực cụ thể trong CSDL Thư viện | Tệp / Vị trí |
|---|---|---|
| **Clustered B+-Tree (17.1.1 / 17.3.2)** | `PRIMARY KEY (ma_dau_sach)`, `(ma_ban_sao)`, `(ma_phieu)` trong InnoDB lưu dữ liệu hàng trực tiếp tại lá B+-Tree | `sql/01_schema_mysql.sql` |
| **Secondary Index trên khóa duy nhất (17.1.3)** | `UNIQUE (isbn)` trên `dau_sach`, `UNIQUE (ma_vach)` trên `ban_sao_sach`, `UNIQUE (ma_so_the)` trên `doc_gia` | `library/models.py` |
| **Ordered Index on Multiple Attributes (17.4.1)** | Composite index `idx_dau_sach_the_loai_nam (ma_the_loai, nam_xuat_ban)` và `idx_ban_sao_dau_sach_trang_thai (ma_dau_sach, trang_thai)` | `sql/01_schema_mysql.sql` |
| **Index Tuning & Function Trap (17.5.3, 17.6.3)** | So sánh `WHERE LEFT(tac_gia, 5) = 'Ramez'` (Full Scan) và `WHERE tac_gia LIKE 'Ramez%'` (Range Index Scan) | `sql/05_chapter17_indexing_demo_mysql.sql`, trang `/chapter17/` |
| **Covering Index (17.6.4)** | `SELECT ma_the_loai, nam_xuat_ban, ma_dau_sach FROM dau_sach WHERE ma_the_loai = ... AND nam_xuat_ban >= ...` đọc trực tiếp từ cây index | `sql/05_chapter17_indexing_demo_mysql.sql` |

---

## 3. Dàn ý Slide Thuyết trình (10–12 phút)

1. **Slide 1 — Giới thiệu đề tài:** Phần 1 (CSDL Thư viện Đại học) + Phần 2 (Chương 17: Indexing & Physical Database Design).
2. **Slide 2 — Mô hình hóa Phần 1:** ERD 8 bảng, chuẩn hóa 1NF → 2NF → 3NF, ràng buộc toàn vẹn & giao dịch mượn/trả.
3. **Slide 3 — Vì sao cần Index (Chương 17)?** So sánh Linear Search ($O(b)$) vs Binary Search / Index ($O(\log b_i)$).
4. **Slide 4 — Single-Level Ordered Indexes:** Primary (nondense), Clustering (nondense, non-key), Secondary (dense).
5. **Slide 5 — Multilevel Index & B+-Tree:** Tại sao RDBMS (MySQL InnoDB) dùng B+-Tree thay vì B-Tree (fan-out cao, nối lá `Pnext` hỗ trợ range query).
6. **Slide 6 — Composite Index, Hash, Bitmap & Physical Design Decisions:** Quy tắc chọn index, trade-off đọc/ghi (Section 17.7).
7. **Slide 7 — Demo trực tiếp trên Web App:**
   - Nghiệp vụ mượn/trả sách với transaction thực tế.
   - Bộ tính toán thông số B+-Tree (Example 6 & 7).
   - Chạy `EXPLAIN` trực tiếp so sánh Indexed Search vs Full Table Scan trên hàng nghìn bản ghi.
8. **Slide 8 — Kết luận & Hỏi đáp.**

---

## 4. Câu hỏi dự kiến khi Bảo vệ Đồ án

1. **Tại sao một bảng chỉ có tối đa 1 Primary/Clustering Index nhưng có nhiều Secondary Index?**
   - *Trả lời:* Vì Primary và Clustering Index gắn với **thứ tự sắp xếp vật lý** của các bản ghi trên đĩa; một tệp chỉ có thể sắp theo 1 thứ tự vật lý duy nhất. Secondary Index là cấu trúc phụ trợ bên ngoài nên có thể tạo nhiều chỉ mục theo các trường khác nhau.
2. **Tại sao B+-Tree được ưa chuộng hơn B-Tree trong hầu hết RDBMS?**
   - *Trả lời:* Nút trong của B+-Tree không chứa con trỏ dữ liệu $Pr_i$, nên chứa được nhiều khóa hơn (bậc $p$ lớn hơn), cây thấp hơn và ít lần đọc block đĩa hơn. Ngoài ra các nút lá được nối thành danh sách liên kết giúp duyệt khoảng (`BETWEEN`, `>=`, `ORDER BY`) cực nhanh.
3. **Nếu đánh index cho tất cả các cột thì có tốt không?**
   - *Trả lời:* Không. Theo mục 17.7.2, mỗi chỉ mục làm tốn thêm dung lượng lưu trữ và tạo chi phí cập nhật (overhead) mỗi khi `INSERT`, `UPDATE`, `DELETE` thực thi. Chỉ nên đánh index trên khóa chính, khóa ngoại thường xuyên `JOIN`, và các cột xuất hiện ở điều kiện lọc `WHERE` có độ chọn lọc cao.
4. **Trong đồ án thư viện, làm sao đảm bảo 2 thủ thư không cho mượn cùng một quyển sách tại cùng thời điểm?**
   - *Trả lời:* Bọc toàn bộ thao tác kiểm tra `trang_thai = 'CoSan'`, tạo `phieu_muon`, thêm `chi_tiet_muon_tra` và cập nhật `ban_sao_sach.trang_thai = 'DangMuon'` trong một giao dịch nguyên tử (`transaction.atomic()` / `START TRANSACTION` kết hợp `SELECT ... FOR UPDATE` trên MySQL InnoDB). Nếu có xung đột hoặc lỗi, toàn bộ giao dịch được `ROLLBACK`.
