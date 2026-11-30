-- ============================================================================
-- 04_views_triggers_mysql.sql
-- Views báo cáo thực tế & Trigger bảo vệ tính toàn vẹn khi thao tác trực tiếp trên SQL
-- ============================================================================

USE library_db;

-- VIEW 1: Danh sách các cuốn sách đang mượn và trạng thái quá hạn
CREATE OR REPLACE VIEW v_sach_dang_muon_qua_han AS
SELECT
    pm.ma_phieu,
    dg.ma_so_the,
    dg.ho_ten AS ten_doc_gia,
    dg.email,
    ds.tieu_de,
    bs.ma_vach,
    pm.ngay_muon,
    pm.han_tra,
    GREATEST(DATEDIFF(CURRENT_DATE, pm.han_tra), 0) AS so_ngay_tre,
    GREATEST(DATEDIFF(CURRENT_DATE, pm.han_tra), 0) * 5000 AS tien_phat_tam_tinh
FROM chi_tiet_muon_tra ct
INNER JOIN phieu_muon pm ON ct.ma_phieu = pm.ma_phieu
INNER JOIN doc_gia dg ON pm.ma_doc_gia = dg.ma_doc_gia
INNER JOIN ban_sao_sach bs ON ct.ma_ban_sao = bs.ma_ban_sao
INNER JOIN dau_sach ds ON bs.ma_dau_sach = ds.ma_dau_sach
WHERE ct.ngay_tra_thuc_te IS NULL;

-- VIEW 2: Tổng hợp tình trạng kho sách theo từng đầu sách
CREATE OR REPLACE VIEW v_thong_ke_dau_sach AS
SELECT
    ds.ma_dau_sach,
    ds.isbn,
    ds.tieu_de,
    ds.tac_gia,
    tl.ten_the_loai,
    nxb.ten_nxb,
    COUNT(bs.ma_ban_sao) AS tong_ban_sao,
    SUM(CASE WHEN bs.trang_thai = 'CoSan' THEN 1 ELSE 0 END) AS ban_co_san,
    SUM(CASE WHEN bs.trang_thai = 'DangMuon' THEN 1 ELSE 0 END) AS ban_dang_muon,
    SUM(CASE WHEN bs.trang_thai = 'Mat' THEN 1 ELSE 0 END) AS ban_mat
FROM dau_sach ds
INNER JOIN the_loai tl ON ds.ma_the_loai = tl.ma_the_loai
INNER JOIN nha_xuat_ban nxb ON ds.ma_nxb = nxb.ma_nxb
LEFT JOIN ban_sao_sach bs ON ds.ma_dau_sach = bs.ma_dau_sach
GROUP BY ds.ma_dau_sach, ds.isbn, ds.tieu_de, ds.tac_gia, tl.ten_the_loai, nxb.ten_nxb;

-- TRIGGER: Ngăn chèn chi tiết mượn nếu độc giả đang BiKhoa hoặc bản sao không CoSan
DROP TRIGGER IF EXISTS trg_before_insert_chi_tiet;
DELIMITER $$
CREATE TRIGGER trg_before_insert_chi_tiet
BEFORE INSERT ON chi_tiet_muon_tra
FOR EACH ROW
BEGIN
    DECLARE v_copy_status VARCHAR(20);
    DECLARE v_member_status VARCHAR(20);

    SELECT trang_thai INTO v_copy_status
    FROM ban_sao_sach
    WHERE ma_ban_sao = NEW.ma_ban_sao;

    IF v_copy_status <> 'CoSan' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Ban sao sach khong o trang thai CoSan de cho muon.';
    END IF;

    SELECT dg.trang_thai INTO v_member_status
    FROM phieu_muon pm
    INNER JOIN doc_gia dg ON pm.ma_doc_gia = dg.ma_doc_gia
    WHERE pm.ma_phieu = NEW.ma_phieu;

    IF v_member_status <> 'HoatDong' THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Doc gia dang bi khoa the, khong the lap chi tiet muon.';
    END IF;
END$$
DELIMITER ;
