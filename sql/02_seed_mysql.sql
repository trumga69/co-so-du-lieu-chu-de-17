-- ============================================================================
-- 02_seed_mysql.sql
-- Dữ liệu mẫu hợp lệ và nhất quán cho Hệ thống Quản lý Thư viện Đại học
-- ============================================================================

USE library_db;

INSERT INTO khoa (ten_khoa, van_phong) VALUES
('Công nghệ Thông tin', 'Nhà B1 - P.302'),
('Khoa học Dữ liệu & AI', 'Nhà B1 - P.405'),
('Kinh tế & Quản trị', 'Nhà A2 - P.201'),
('Điện - Điện tử', 'Nhà C3 - P.108');

INSERT INTO the_loai (ten_the_loai, mo_ta) VALUES
('Cơ sở dữ liệu', 'Thiết kế CSDL, mô hình quan hệ, chỉ mục, giao dịch'),
('Lập trình & Thuật toán', 'Cấu trúc dữ liệu, giải thuật, Python, Java, C++'),
('Mạng & An toàn thông tin', 'Mạng máy tính, bảo mật hệ thống, mã hóa'),
('Trí tuệ nhân tạo', 'Học máy, học sâu, xử lý ngôn ngữ tự nhiên'),
('Quản trị & Kinh doanh', 'Quản trị dự án, phân tích kinh doanh');

INSERT INTO nha_xuat_ban (ten_nxb, dia_chi, website) VALUES
('Pearson Education', 'London, UK', 'https://www.pearson.com'),
('NXB Đại học Quốc gia TP.HCM', 'TP. Hồ Chí Minh', 'https://vnuhcmpress.edu.vn'),
('O''Reilly Media', 'Sebastopol, CA, USA', 'https://www.oreilly.com'),
('NXB Khoa học và Kỹ thuật', 'Hà Nội', 'https://nxbkhkt.com.vn');

INSERT INTO dau_sach (isbn, tieu_de, tac_gia, nam_xuat_ban, ma_the_loai, ma_nxb, ngon_ngu, ke_sach) VALUES
('9780133970777', 'Fundamentals of Database Systems (7th Ed.)', 'Ramez Elmasri, Shamkant B. Navathe', 2016, 1, 1, 'Tieng Anh', 'CSDL-01'),
('9780078022159', 'Database System Concepts (7th Ed.)', 'Abraham Silberschatz, Henry F. Korth', 2019, 1, 1, 'Tieng Anh', 'CSDL-02'),
('9781492082798', 'Designing Data-Intensive Applications', 'Martin Kleppmann', 2017, 1, 3, 'Tieng Anh', 'CSDL-03'),
('9786047365128', 'Giáo trình Cơ sở dữ liệu', 'Nguyễn Bá Tường', 2021, 1, 2, 'Tieng Viet', 'CSDL-04'),
('9780262046305', 'Introduction to Algorithms (4th Ed.)', 'Thomas H. Cormen, Charles E. Leiserson', 2022, 2, 1, 'Tieng Anh', 'LT-01'),
('9781491957660', 'Fluent Python (2nd Ed.)', 'Luciano Ramalho', 2022, 2, 3, 'Tieng Anh', 'LT-02'),
('9786046719823', 'An toàn và Bảo mật Hệ thống Thông tin', 'Trần Minh Quang', 2022, 3, 4, 'Tieng Viet', 'AT-01'),
('9781098103828', 'Hands-On Machine Learning (3rd Ed.)', 'Aurélien Géron', 2023, 4, 3, 'Tieng Anh', 'AI-01');

INSERT INTO ban_sao_sach (ma_dau_sach, ma_vach, tinh_trang, trang_thai, ngay_nhap) VALUES
(1, 'LIB-0001-A', 'Tot', 'DangMuon', '2024-09-01'),
(1, 'LIB-0001-B', 'Moi', 'CoSan', '2025-01-15'),
(2, 'LIB-0002-A', 'Tot', 'CoSan', '2024-09-01'),
(3, 'LIB-0003-A', 'Moi', 'DangMuon', '2025-02-10'),
(4, 'LIB-0004-A', 'Tot', 'CoSan', '2024-10-05'),
(4, 'LIB-0004-B', 'Cu', 'CoSan', '2023-08-20'),
(5, 'LIB-0005-A', 'Moi', 'DangMuon', '2025-03-01'),
(6, 'LIB-0006-A', 'Tot', 'CoSan', '2025-02-20'),
(7, 'LIB-0007-A', 'Tot', 'CoSan', '2024-11-11'),
(8, 'LIB-0008-A', 'Moi', 'CoSan', '2025-04-01');

INSERT INTO doc_gia (ma_so_the, ho_ten, email, so_dien_thoai, loai_doc_gia, ma_khoa, ngay_dang_ky, trang_thai) VALUES
('SV2023001', 'Nguyễn Minh Anh', 'anh.nm23@example.edu.vn', '0901234001', 'SinhVien', 1, '2023-09-05', 'HoatDong'),
('SV2023002', 'Trần Hoàng Nam', 'nam.th23@example.edu.vn', '0901234002', 'SinhVien', 1, '2023-09-05', 'HoatDong'),
('SV2024015', 'Lê Thu Hà', 'ha.lt24@example.edu.vn', '0901234015', 'SinhVien', 2, '2024-09-10', 'HoatDong'),
('GV1001', 'TS. Phạm Văn Hùng', 'hung.pv@example.edu.vn', '0912345001', 'GiangVien', 1, '2021-03-01', 'HoatDong'),
('SV2022088', 'Võ Quốc Bảo', 'bao.vq22@example.edu.vn', '0901234088', 'SinhVien', 3, '2022-09-04', 'BiKhoa');

-- Phiếu mượn 1: Đã hoàn tất
INSERT INTO phieu_muon (ma_doc_gia, ngay_muon, han_tra, trang_thai, ghi_chu) VALUES
(1, '2026-10-01', '2026-10-15', 'HoanTat', 'Trả đúng hạn'),
(2, '2026-11-01', '2026-11-15', 'QuaHan', 'Đang trễ hạn cần nhắc'),
(3, '2026-11-20', '2026-12-04', 'DangMuon', 'Mượn phục vụ đồ án');

INSERT INTO chi_tiet_muon_tra (ma_phieu, ma_ban_sao, ngay_tra_thuc_te, tien_phat, tinh_trang_khi_tra) VALUES
(1, 2, '2026-10-12', 0.00, 'Tot'),
(2, 1, NULL, 0.00, NULL),
(2, 4, NULL, 0.00, NULL),
(3, 7, NULL, 0.00, NULL);
