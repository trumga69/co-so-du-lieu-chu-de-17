-- ============================================================================
-- 03_queries_mysql.sql
-- Tập hợp các truy vấn SQL trọng tâm (SELECT, JOIN, GROUP BY, HAVING, Subquery, Transaction)
-- ============================================================================

USE library_db;

-- Q1. INNER JOIN nhiều bảng: Danh sách bản sao sách còn sẵn kèm đầu sách, thể loại và NXB
SELECT
    ds.ma_dau_sach,
    ds.isbn,
    ds.tieu_de,
    ds.tac_gia,
    tl.ten_the_loai,
    nxb.ten_nxb,
    bs.ma_vach,
    bs.tinh_trang,
    ds.ke_sach
FROM ban_sao_sach bs
INNER JOIN dau_sach ds ON bs.ma_dau_sach = ds.ma_dau_sach
INNER JOIN the_loai tl ON ds.ma_the_loai = tl.ma_the_loai
INNER JOIN nha_xuat_ban nxb ON ds.ma_nxb = nxb.ma_nxb
WHERE bs.trang_thai = 'CoSan'
ORDER BY ds.tieu_de ASC, bs.ma_vach ASC;

-- Q2. LEFT JOIN + GROUP BY + Aggregate: Thống kê tổng bản sao và bản sao còn sẵn của từng đầu sách
SELECT
    ds.ma_dau_sach,
    ds.tieu_de,
    tl.ten_the_loai,
    COUNT(bs.ma_ban_sao) AS tong_ban_sao,
    SUM(CASE WHEN bs.trang_thai = 'CoSan' THEN 1 ELSE 0 END) AS so_ban_co_san,
    SUM(CASE WHEN bs.trang_thai = 'DangMuon' THEN 1 ELSE 0 END) AS so_ban_dang_muon
FROM dau_sach ds
INNER JOIN the_loai tl ON ds.ma_the_loai = tl.ma_the_loai
LEFT JOIN ban_sao_sach bs ON ds.ma_dau_sach = bs.ma_dau_sach
GROUP BY ds.ma_dau_sach, ds.tieu_de, tl.ten_the_loai
ORDER BY tong_ban_sao DESC, ds.tieu_de ASC;

-- Q3. GROUP BY + HAVING: Thống kê các khoa có từ 2 độc giả trở lên và số lượt mượn
SELECT
    k.ma_khoa,
    k.ten_khoa,
    COUNT(DISTINCT dg.ma_doc_gia) AS so_doc_gia,
    COUNT(pm.ma_phieu) AS tong_phieu_muon
FROM khoa k
INNER JOIN doc_gia dg ON k.ma_khoa = dg.ma_khoa
LEFT JOIN phieu_muon pm ON dg.ma_doc_gia = pm.ma_doc_gia
GROUP BY k.ma_khoa, k.ten_khoa
HAVING COUNT(DISTINCT dg.ma_doc_gia) >= 2
ORDER BY tong_phieu_muon DESC;

-- Q4. Subquery (NOT EXISTS): Tìm các đầu sách chưa từng được mượn lần nào
SELECT ds.ma_dau_sach, ds.isbn, ds.tieu_de, ds.tac_gia
FROM dau_sach ds
WHERE NOT EXISTS (
    SELECT 1
    FROM ban_sao_sach bs
    INNER JOIN chi_tiet_muon_tra ct ON bs.ma_ban_sao = ct.ma_ban_sao
    WHERE bs.ma_dau_sach = ds.ma_dau_sach
);

-- Q5. Subquery + Aggregate: Độc giả có số lượng sách đang mượn lớn hơn mức trung bình
SELECT dg.ma_so_the, dg.ho_ten, COUNT(ct.ma_chi_tiet) AS so_sach_chua_tra
FROM doc_gia dg
INNER JOIN phieu_muon pm ON dg.ma_doc_gia = pm.ma_doc_gia
INNER JOIN chi_tiet_muon_tra ct ON pm.ma_phieu = ct.ma_phieu
WHERE ct.ngay_tra_thuc_te IS NULL
GROUP BY dg.ma_doc_gia, dg.ma_so_the, dg.ho_ten
HAVING COUNT(ct.ma_chi_tiet) >= (
    SELECT AVG(cnt)
    FROM (
        SELECT COUNT(*) AS cnt
        FROM phieu_muon p2
        INNER JOIN chi_tiet_muon_tra c2 ON p2.ma_phieu = c2.ma_phieu
        WHERE c2.ngay_tra_thuc_te IS NULL
        GROUP BY p2.ma_doc_gia
    ) sub
);

-- Q6. Giao dịch (ACID Transaction) minh họa quy trình Mượn Sách nguyên tử
START TRANSACTION;
    -- Khóa dòng bản sao để tránh 2 thủ thư cho mượn cùng 1 cuốn đồng thời
    SELECT trang_thai FROM ban_sao_sach WHERE ma_ban_sao = 3 FOR UPDATE;

    INSERT INTO phieu_muon (ma_doc_gia, ngay_muon, han_tra, trang_thai, ghi_chu)
    VALUES (1, CURRENT_DATE, DATE_ADD(CURRENT_DATE, INTERVAL 14 DAY), 'DangMuon', 'Mượn qua transaction SQL');

    SET @new_phieu_id = LAST_INSERT_ID();

    INSERT INTO chi_tiet_muon_tra (ma_phieu, ma_ban_sao, tien_phat)
    VALUES (@new_phieu_id, 3, 0.00);

    UPDATE ban_sao_sach SET trang_thai = 'DangMuon' WHERE ma_ban_sao = 3;
COMMIT;
