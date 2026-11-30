-- ============================================================================
-- 01_schema_mysql.sql
-- Hệ thống Quản lý Thư viện Đại học (MySQL 8.0+)
-- Bao gồm DDL 8 bảng nghiệp vụ (chuẩn 3NF), ràng buộc toàn vẹn & chỉ mục
-- ============================================================================

CREATE DATABASE IF NOT EXISTS library_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE library_db;

-- Xóa bảng theo thứ tự phụ thuộc khóa ngoại khi khởi tạo lại
DROP TABLE IF EXISTS chi_tiet_muon_tra;
DROP TABLE IF EXISTS phieu_muon;
DROP TABLE IF EXISTS ban_sao_sach;
DROP TABLE IF EXISTS dau_sach;
DROP TABLE IF EXISTS nha_xuat_ban;
DROP TABLE IF EXISTS the_loai;
DROP TABLE IF EXISTS doc_gia;
DROP TABLE IF EXISTS khoa;

-- 1. Bảng KHOA
CREATE TABLE khoa (
    ma_khoa INT AUTO_INCREMENT PRIMARY KEY,
    ten_khoa VARCHAR(120) NOT NULL UNIQUE,
    van_phong VARCHAR(100) NULL
) ENGINE=InnoDB;

-- 2. Bảng DOC_GIA
CREATE TABLE doc_gia (
    ma_doc_gia INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL UNIQUE,
    ma_so_the VARCHAR(20) NOT NULL UNIQUE,
    ho_ten VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    so_dien_thoai VARCHAR(20) NULL,
    loai_doc_gia VARCHAR(20) NOT NULL DEFAULT 'SinhVien',
    ma_khoa INT NOT NULL,
    ngay_dang_ky DATE NOT NULL DEFAULT (CURRENT_DATE),
    trang_thai VARCHAR(20) NOT NULL DEFAULT 'HoatDong',
    CONSTRAINT chk_doc_gia_loai CHECK (loai_doc_gia IN ('SinhVien', 'GiangVien')),
    CONSTRAINT chk_doc_gia_trang_thai CHECK (trang_thai IN ('HoatDong', 'BiKhoa')),
    CONSTRAINT fk_doc_gia_khoa FOREIGN KEY (ma_khoa)
        REFERENCES khoa(ma_khoa)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 3. Bảng THE_LOAI
CREATE TABLE the_loai (
    ma_the_loai INT AUTO_INCREMENT PRIMARY KEY,
    ten_the_loai VARCHAR(100) NOT NULL UNIQUE,
    mo_ta TEXT NULL
) ENGINE=InnoDB;

-- 4. Bảng NHA_XUAT_BAN
CREATE TABLE nha_xuat_ban (
    ma_nxb INT AUTO_INCREMENT PRIMARY KEY,
    ten_nxb VARCHAR(150) NOT NULL UNIQUE,
    dia_chi VARCHAR(255) NULL,
    website VARCHAR(200) NULL
) ENGINE=InnoDB;

-- 5. Bảng DAU_SACH
CREATE TABLE dau_sach (
    ma_dau_sach INT AUTO_INCREMENT PRIMARY KEY,
    isbn VARCHAR(20) NOT NULL UNIQUE,
    tieu_de VARCHAR(255) NOT NULL,
    tac_gia VARCHAR(200) NOT NULL,
    nam_xuat_ban SMALLINT NOT NULL,
    ma_the_loai INT NOT NULL,
    ma_nxb INT NOT NULL,
    ngon_ngu VARCHAR(50) NOT NULL DEFAULT 'Tieng Viet',
    ke_sach VARCHAR(30) NOT NULL DEFAULT 'A1-01',
    CONSTRAINT chk_dau_sach_nam CHECK (nam_xuat_ban BETWEEN 1900 AND 2100),
    CONSTRAINT fk_dau_sach_the_loai FOREIGN KEY (ma_the_loai)
        REFERENCES the_loai(ma_the_loai)
        ON DELETE RESTRICT
        ON UPDATE CASCADE,
    CONSTRAINT fk_dau_sach_nxb FOREIGN KEY (ma_nxb)
        REFERENCES nha_xuat_ban(ma_nxb)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 6. Bảng BAN_SAO_SACH
CREATE TABLE ban_sao_sach (
    ma_ban_sao INT AUTO_INCREMENT PRIMARY KEY,
    ma_dau_sach INT NOT NULL,
    ma_vach VARCHAR(30) NOT NULL UNIQUE,
    tinh_trang VARCHAR(20) NOT NULL DEFAULT 'Moi',
    trang_thai VARCHAR(20) NOT NULL DEFAULT 'CoSan',
    ngay_nhap DATE NOT NULL DEFAULT (CURRENT_DATE),
    CONSTRAINT chk_ban_sao_tinh_trang CHECK (tinh_trang IN ('Moi', 'Tot', 'Cu', 'HuHong')),
    CONSTRAINT chk_ban_sao_trang_thai CHECK (trang_thai IN ('CoSan', 'DangMuon', 'Mat')),
    CONSTRAINT fk_ban_sao_dau_sach FOREIGN KEY (ma_dau_sach)
        REFERENCES dau_sach(ma_dau_sach)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 7. Bảng PHIEU_MUON
CREATE TABLE phieu_muon (
    ma_phieu INT AUTO_INCREMENT PRIMARY KEY,
    ma_doc_gia INT NOT NULL,
    nguoi_lap_id INT NULL,
    ngay_muon DATE NOT NULL DEFAULT (CURRENT_DATE),
    han_tra DATE NOT NULL,
    trang_thai VARCHAR(20) NOT NULL DEFAULT 'DangMuon',
    ghi_chu TEXT NULL,
    CONSTRAINT chk_phieu_muon_han_tra CHECK (han_tra >= ngay_muon),
    CONSTRAINT chk_phieu_muon_trang_thai CHECK (trang_thai IN ('DangMuon', 'DaTraMotPhan', 'HoanTat', 'QuaHan')),
    CONSTRAINT fk_phieu_muon_doc_gia FOREIGN KEY (ma_doc_gia)
        REFERENCES doc_gia(ma_doc_gia)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- 8. Bảng CHI_TIET_MUON_TRA
CREATE TABLE chi_tiet_muon_tra (
    ma_chi_tiet INT AUTO_INCREMENT PRIMARY KEY,
    ma_phieu INT NOT NULL,
    ma_ban_sao INT NOT NULL,
    ngay_tra_thuc_te DATE NULL,
    tien_phat DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    tinh_trang_khi_tra VARCHAR(50) NULL,
    CONSTRAINT uq_chi_tiet_phieu_ban_sao UNIQUE (ma_phieu, ma_ban_sao),
    CONSTRAINT chk_chi_tiet_tien_phat CHECK (tien_phat >= 0),
    CONSTRAINT fk_chi_tiet_phieu FOREIGN KEY (ma_phieu)
        REFERENCES phieu_muon(ma_phieu)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    CONSTRAINT fk_chi_tiet_ban_sao FOREIGN KEY (ma_ban_sao)
        REFERENCES ban_sao_sach(ma_ban_sao)
        ON DELETE RESTRICT
        ON UPDATE CASCADE
) ENGINE=InnoDB;

-- ============================================================================
-- CHỈ MỤC PHỤ (SECONDARY & COMPOSITE B+-TREE INDEXES — CHƯƠNG 17)
-- ============================================================================
CREATE INDEX idx_dau_sach_tac_gia ON dau_sach(tac_gia);
CREATE INDEX idx_dau_sach_the_loai_nam ON dau_sach(ma_the_loai, nam_xuat_ban);
CREATE INDEX idx_ban_sao_dau_sach_trang_thai ON ban_sao_sach(ma_dau_sach, trang_thai);
CREATE INDEX idx_doc_gia_khoa_trang_thai ON doc_gia(ma_khoa, trang_thai);
CREATE INDEX idx_phieu_muon_trang_thai_han_tra ON phieu_muon(trang_thai, han_tra);
CREATE INDEX idx_chi_tiet_chua_tra ON chi_tiet_muon_tra(ngay_tra_thuc_te);
