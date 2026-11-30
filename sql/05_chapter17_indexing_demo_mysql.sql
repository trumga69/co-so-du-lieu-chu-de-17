-- ============================================================================
-- 05_chapter17_indexing_demo_mysql.sql
-- Minh họa Chương 17 (Elmasri & Navathe 7th Ed.):
-- Clustered B+-Tree (PRIMARY KEY), Secondary B+-Tree, Composite Index, Tuning
-- ============================================================================

USE library_db;

-- 1. Kiểm tra danh sách B+-Tree indexes đang tồn tại trên bảng dau_sach & ban_sao_sach
SHOW INDEX FROM dau_sach;
SHOW INDEX FROM ban_sao_sach;

-- 2. Mục 17.1.1 / 17.3.2: Truy vấn dùng Clustered Index (PRIMARY KEY trong InnoDB)
EXPLAIN
SELECT ma_dau_sach, isbn, tieu_de
FROM dau_sach
WHERE ma_dau_sach = 1;

-- 3. Mục 17.1.3 / 17.3.2: Truy vấn dùng Secondary Index trên cột khóa (UNIQUE isbn)
EXPLAIN
SELECT ma_dau_sach, tieu_de, tac_gia
FROM dau_sach
WHERE isbn = '9780133970777';

-- 4. Mục 17.4.1: Ordered Index on Multiple Attributes (Composite Index)
-- Tận dụng idx_dau_sach_the_loai_nam(ma_the_loai, nam_xuat_ban) cho truy vấn khoảng (range query)
EXPLAIN
SELECT ma_dau_sach, tieu_de, nam_xuat_ban
FROM dau_sach
WHERE ma_the_loai = 1 AND nam_xuat_ban >= 2016;

-- 5. Mục 17.5.3 & 17.6.3 (Index Tuning):
-- Trường hợp 5a: Áp dụng hàm lên cột làm vô hiệu hóa B+-Tree index -> Full Table Scan (type = ALL)
EXPLAIN
SELECT ma_dau_sach, tieu_de
FROM dau_sach
WHERE LEFT(tac_gia, 5) = 'Ramez';

-- Trường hợp 5b: Viết lại bằng prefix LIKE 'Ramez%' -> Dùng Index Range Scan (type = range)
EXPLAIN
SELECT ma_dau_sach, tieu_de
FROM dau_sach
WHERE tac_gia LIKE 'Ramez%';

-- 6. Mục 17.6.4 (Covering Index): Chỉ đọc cột có mặt trong index mà không cần tra về bảng chính
EXPLAIN
SELECT ma_the_loai, nam_xuat_ban, ma_dau_sach
FROM dau_sach
WHERE ma_the_loai = 1 AND nam_xuat_ban >= 2015;
