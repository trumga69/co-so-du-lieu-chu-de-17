from datetime import date, timedelta
from decimal import Decimal
import os
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from library.models import (
    BanSaoSach,
    ChiTietMuonTra,
    DauSach,
    DocGia,
    Khoa,
    NhaXuatBan,
    PhieuMuon,
    TheLoai,
)


class Command(BaseCommand):
    help = "Khởi tạo dữ liệu mẫu an toàn (idempotent) cho Hệ thống Thư viện & Demo Chương 17."

    def add_arguments(self, parser):
        parser.add_argument(
            "--benchmark-books",
            type=int,
            default=2000,
            help="Số lượng đầu sách thử nghiệm bổ sung phục vụ demo chỉ mục Chương 17 (mặc định: 2000).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Tài khoản demo phục vụ kiểm thử (không hardcode mật khẩu thật trong code sản xuất)
        admin_pass = os.getenv("DEMO_ADMIN_PASSWORD", "DemoAdmin@2026")
        member_pass = os.getenv("DEMO_MEMBER_PASSWORD", "DemoMember@2026")

        admin_user, created_admin = User.objects.get_or_create(
            username="thuthu_demo",
            defaults={
                "email": "thuthu.demo@example.edu.vn",
                "first_name": "Thủ thư",
                "last_name": "Demo",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created_admin:
            admin_user.set_password(admin_pass)
            admin_user.save()

        reader_user, created_reader = User.objects.get_or_create(
            username="sinhvien_demo",
            defaults={
                "email": "anh.nm23@example.edu.vn",
                "first_name": "Minh Anh",
                "last_name": "Nguyễn",
                "is_staff": False,
                "is_superuser": False,
            },
        )
        if created_reader:
            reader_user.set_password(member_pass)
            reader_user.save()

        # 2. Khoa
        khoas = {}
        for ten, vp in [
            ("Công nghệ Thông tin", "Nhà B1 - P.302"),
            ("Khoa học Dữ liệu & AI", "Nhà B1 - P.405"),
            ("Kinh tế & Quản trị", "Nhà A2 - P.201"),
            ("Điện - Điện tử", "Nhà C3 - P.108"),
        ]:
            obj, _ = Khoa.objects.get_or_create(ten_khoa=ten, defaults={"van_phong": vp})
            khoas[ten] = obj

        # 3. Thể loại
        the_loais = {}
        for ten, mt in [
            ("Cơ sở dữ liệu", "Thiết kế CSDL, mô hình quan hệ, chỉ mục, giao dịch"),
            ("Lập trình & Thuật toán", "Cấu trúc dữ liệu, giải thuật, Python, Java, C++"),
            ("Mạng & An toàn thông tin", "Mạng máy tính, bảo mật hệ thống, mã hóa"),
            ("Trí tuệ nhân tạo", "Học máy, học sâu, xử lý ngôn ngữ tự nhiên"),
            ("Quản trị & Kinh doanh", "Quản trị dự án, phân tích kinh doanh"),
        ]:
            obj, _ = TheLoai.objects.get_or_create(ten_the_loai=ten, defaults={"mo_ta": mt})
            the_loais[ten] = obj

        # 4. Nhà xuất bản
        nxbs = {}
        for ten, dc, web in [
            ("Pearson Education", "London, UK", "https://www.pearson.com"),
            ("NXB Đại học Quốc gia TP.HCM", "TP. Hồ Chí Minh", "https://vnuhcmpress.edu.vn"),
            ("O'Reilly Media", "Sebastopol, CA, USA", "https://www.oreilly.com"),
            ("NXB Khoa học và Kỹ thuật", "Hà Nội", "https://nxbkhkt.com.vn"),
        ]:
            obj, _ = NhaXuatBan.objects.get_or_create(
                ten_nxb=ten, defaults={"dia_chi": dc, "website": web}
            )
            nxbs[ten] = obj

        # 5. Đầu sách cốt lõi
        core_books = [
            ("9780133970777", "Fundamentals of Database Systems (7th Ed.)", "Ramez Elmasri, Shamkant B. Navathe", 2016, "Cơ sở dữ liệu", "Pearson Education", "Tieng Anh", "CSDL-01"),
            ("9780078022159", "Database System Concepts (7th Ed.)", "Abraham Silberschatz, Henry F. Korth", 2019, "Cơ sở dữ liệu", "Pearson Education", "Tieng Anh", "CSDL-02"),
            ("9781492082798", "Designing Data-Intensive Applications", "Martin Kleppmann", 2017, "Cơ sở dữ liệu", "O'Reilly Media", "Tieng Anh", "CSDL-03"),
            ("9786047365128", "Giáo trình Cơ sở dữ liệu", "Nguyễn Bá Tường", 2021, "Cơ sở dữ liệu", "NXB Đại học Quốc gia TP.HCM", "Tieng Viet", "CSDL-04"),
            ("9780262046305", "Introduction to Algorithms (4th Ed.)", "Thomas H. Cormen, Charles E. Leiserson", 2022, "Lập trình & Thuật toán", "Pearson Education", "Tieng Anh", "LT-01"),
            ("9781491957660", "Fluent Python (2nd Ed.)", "Luciano Ramalho", 2022, "Lập trình & Thuật toán", "O'Reilly Media", "Tieng Anh", "LT-02"),
            ("9786046719823", "An toàn và Bảo mật Hệ thống Thông tin", "Trần Minh Quang", 2022, "Mạng & An toàn thông tin", "NXB Khoa học và Kỹ thuật", "Tieng Viet", "AT-01"),
            ("9781098103828", "Hands-On Machine Learning (3rd Ed.)", "Aurélien Géron", 2023, "Trí tuệ nhân tạo", "O'Reilly Media", "Tieng Anh", "AI-01"),
        ]
        book_objs = {}
        for isbn, td, tg, nam, tl, nxb, nn, ke in core_books:
            obj, _ = DauSach.objects.get_or_create(
                isbn=isbn,
                defaults={
                    "tieu_de": td,
                    "tac_gia": tg,
                    "nam_xuat_ban": nam,
                    "the_loai": the_loais[tl],
                    "nha_xuat_ban": nxbs[nxb],
                    "ngon_ngu": nn,
                    "ke_sach": ke,
                },
            )
            book_objs[isbn] = obj

        # 6. Bản sao sách
        copies_data = [
            ("LIB-0001-A", "9780133970777", "Tot", "DangMuon"),
            ("LIB-0001-B", "9780133970777", "Moi", "CoSan"),
            ("LIB-0002-A", "9780078022159", "Tot", "CoSan"),
            ("LIB-0003-A", "9781492082798", "Moi", "DangMuon"),
            ("LIB-0004-A", "9786047365128", "Tot", "CoSan"),
            ("LIB-0004-B", "9786047365128", "Cu", "CoSan"),
            ("LIB-0005-A", "9780262046305", "Moi", "DangMuon"),
            ("LIB-0006-A", "9781491957660", "Tot", "CoSan"),
            ("LIB-0007-A", "9786046719823", "Tot", "CoSan"),
            ("LIB-0008-A", "9781098103828", "Moi", "CoSan"),
        ]
        copy_objs = {}
        for mv, isbn, tt_vat_ly, tt_luu_thong in copies_data:
            obj, _ = BanSaoSach.objects.get_or_create(
                ma_vach=mv,
                defaults={
                    "dau_sach": book_objs[isbn],
                    "tinh_trang": tt_vat_ly,
                    "trang_thai": tt_luu_thong,
                    "ngay_nhap": date(2025, 1, 15),
                },
            )
            copy_objs[mv] = obj

        # 7. Độc giả
        members_data = [
            ("SV2023001", "Nguyễn Minh Anh", "anh.nm23@example.edu.vn", "0901234001", "SinhVien", "Công nghệ Thông tin", "HoatDong", reader_user),
            ("SV2023002", "Trần Hoàng Nam", "nam.th23@example.edu.vn", "0901234002", "SinhVien", "Công nghệ Thông tin", "HoatDong", None),
            ("SV2024015", "Lê Thu Hà", "ha.lt24@example.edu.vn", "0901234015", "SinhVien", "Khoa học Dữ liệu & AI", "HoatDong", None),
            ("GV1001", "TS. Phạm Văn Hùng", "hung.pv@example.edu.vn", "0912345001", "GiangVien", "Công nghệ Thông tin", "HoatDong", None),
            ("SV2022088", "Võ Quốc Bảo", "bao.vq22@example.edu.vn", "0901234088", "SinhVien", "Kinh tế & Quản trị", "BiKhoa", None),
        ]
        member_objs = {}
        for mst, ht, email, sdt, loai, khoa_name, tt, user_link in members_data:
            obj, _ = DocGia.objects.get_or_create(
                ma_so_the=mst,
                defaults={
                    "user": user_link,
                    "ho_ten": ht,
                    "email": email,
                    "so_dien_thoai": sdt,
                    "loai_doc_gia": loai,
                    "khoa": khoas[khoa_name],
                    "ngay_dang_ky": date(2024, 9, 5),
                    "trang_thai": tt,
                },
            )
            member_objs[mst] = obj

        # 8. Phiếu mượn mẫu (chỉ tạo nếu chưa có phiếu nào)
        today = timezone.localdate()
        if PhieuMuon.objects.count() == 0:
            p1 = PhieuMuon.objects.create(
                doc_gia=member_objs["SV2023001"],
                nguoi_lap=admin_user,
                ngay_muon=today - timedelta(days=30),
                han_tra=today - timedelta(days=16),
                trang_thai="HoanTat",
                ghi_chu="Trả đúng hạn",
            )
            ChiTietMuonTra.objects.create(
                phieu_muon=p1,
                ban_sao=copy_objs["LIB-0001-B"],
                ngay_tra_thuc_te=today - timedelta(days=20),
                tien_phat=Decimal("0.00"),
                tinh_trang_khi_tra="Tot",
            )

            p2 = PhieuMuon.objects.create(
                doc_gia=member_objs["SV2023002"],
                nguoi_lap=admin_user,
                ngay_muon=today - timedelta(days=20),
                han_tra=today - timedelta(days=6),
                trang_thai="QuaHan",
                ghi_chu="Đang trễ hạn cần nhắc",
            )
            ChiTietMuonTra.objects.create(phieu_muon=p2, ban_sao=copy_objs["LIB-0001-A"])
            ChiTietMuonTra.objects.create(phieu_muon=p2, ban_sao=copy_objs["LIB-0003-A"])

            p3 = PhieuMuon.objects.create(
                doc_gia=member_objs["SV2024015"],
                nguoi_lap=admin_user,
                ngay_muon=today - timedelta(days=2),
                han_tra=today + timedelta(days=12),
                trang_thai="DangMuon",
                ghi_chu="Mượn phục vụ đồ án",
            )
            ChiTietMuonTra.objects.create(phieu_muon=p3, ban_sao=copy_objs["LIB-0005-A"])

        # 9. Dữ liệu lớn phục vụ demo chỉ mục Chương 17 (bulk_create an toàn)
        target_bench = max(options["benchmark_books"], 0)
        existing_bench = DauSach.objects.filter(isbn__startswith="9790000").count()
        if existing_bench < target_bench:
            tl_vals = list(the_loais.values())
            nxb_vals = list(nxbs.values())
            bulk = []
            for idx in range(existing_bench + 1, target_bench + 1):
                bulk.append(
                    DauSach(
                        isbn=f"9790000{idx:06d}",
                        tieu_de=f"Chuyên khảo Hệ thống Dữ liệu Tập {idx:04d}",
                        tac_gia=f"Tác giả {idx % 400:03d}",
                        nam_xuat_ban=2000 + (idx % 26),
                        the_loai=tl_vals[idx % len(tl_vals)],
                        nha_xuat_ban=nxb_vals[idx % len(nxb_vals)],
                        ngon_ngu="Tieng Viet" if idx % 2 == 0 else "Tieng Anh",
                        ke_sach=f"K{(idx % 10) + 1}-{(idx % 20) + 1:02d}",
                    )
                )
            DauSach.objects.bulk_create(bulk, batch_size=500, ignore_conflicts=True)

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed hoàn tất: {DauSach.objects.count()} đầu sách, "
                f"{BanSaoSach.objects.count()} bản sao, {DocGia.objects.count()} độc giả."
            )
        )
