from datetime import date, timedelta
from decimal import Decimal
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse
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
from library.services import (
    LibraryBusinessError,
    calculate_chapter17_metrics,
    create_loan_transaction,
    return_book_item,
)


class DatabaseIntegrityAndTransactionTests(TestCase):
    def setUp(self):
        self.khoa = Khoa.objects.create(ten_khoa="CNTT", van_phong="B1")
        self.tl = TheLoai.objects.create(ten_the_loai="CSDL")
        self.nxb = NhaXuatBan.objects.create(ten_nxb="Pearson")
        self.book = DauSach.objects.create(
            isbn="9780133970777",
            tieu_de="Fundamentals of Database Systems",
            tac_gia="Elmasri & Navathe",
            nam_xuat_ban=2016,
            the_loai=self.tl,
            nha_xuat_ban=self.nxb,
        )
        self.copy1 = BanSaoSach.objects.create(dau_sach=self.book, ma_vach="BC-001", trang_thai="CoSan")
        self.copy2 = BanSaoSach.objects.create(dau_sach=self.book, ma_vach="BC-002", trang_thai="CoSan")
        self.member = DocGia.objects.create(
            ma_so_the="SV001",
            ho_ten="Nguyễn Văn A",
            email="a@example.edu.vn",
            khoa=self.khoa,
            trang_thai="HoatDong",
        )

    def test_unique_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DauSach.objects.create(
                    isbn="9780133970777",
                    tieu_de="Trùng ISBN",
                    tac_gia="Ai đó",
                    nam_xuat_ban=2020,
                    the_loai=self.tl,
                    nha_xuat_ban=self.nxb,
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                BanSaoSach.objects.create(dau_sach=self.book, ma_vach="BC-001")

    def test_check_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                DauSach.objects.create(
                    isbn="9780000000001",
                    tieu_de="Năm sai",
                    tac_gia="Ai đó",
                    nam_xuat_ban=1800,
                    the_loai=self.tl,
                    nha_xuat_ban=self.nxb,
                )

        today = timezone.localdate()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PhieuMuon.objects.create(
                    doc_gia=self.member,
                    ngay_muon=today,
                    han_tra=today - timedelta(days=1),
                )

    def test_foreign_key_protect_on_delete(self):
        with self.assertRaises(ProtectedError):
            self.khoa.delete()
        with self.assertRaises(ProtectedError):
            self.book.delete()

    def test_atomic_loan_creation_and_rollback_when_copy_unavailable(self):
        self.copy2.trang_thai = "DangMuon"
        self.copy2.save()

        today = timezone.localdate()
        with self.assertRaises(LibraryBusinessError):
            create_loan_transaction(
                doc_gia_id=self.member.pk,
                ban_sao_ids=[self.copy1.pk, self.copy2.pk],
                han_tra=today + timedelta(days=7),
            )

        # Rollback: không tạo phiếu mượn rác và copy1 vẫn CoSan
        self.assertEqual(PhieuMuon.objects.count(), 0)
        self.copy1.refresh_from_db()
        self.assertEqual(self.copy1.trang_thai, "CoSan")

    def test_locked_member_cannot_borrow(self):
        self.member.trang_thai = "BiKhoa"
        self.member.save()
        with self.assertRaises(LibraryBusinessError):
            create_loan_transaction(
                doc_gia_id=self.member.pk,
                ban_sao_ids=[self.copy1.pk],
                han_tra=timezone.localdate() + timedelta(days=7),
            )

    def test_max_5_books_limit(self):
        copies = [self.copy1, self.copy2]
        for i in range(3, 7):
            copies.append(BanSaoSach.objects.create(dau_sach=self.book, ma_vach=f"BC-00{i}", trang_thai="CoSan"))

        with self.assertRaises(LibraryBusinessError):
            create_loan_transaction(
                doc_gia_id=self.member.pk,
                ban_sao_ids=[c.pk for c in copies],  # 6 cuốn > 5
                han_tra=timezone.localdate() + timedelta(days=14),
            )
        self.assertEqual(PhieuMuon.objects.count(), 0)

    def test_borrow_and_late_return_fine_calculation(self):
        today = timezone.localdate()
        phieu = create_loan_transaction(
            doc_gia_id=self.member.pk,
            ban_sao_ids=[self.copy1.pk],
            han_tra=today + timedelta(days=7),
        )
        self.copy1.refresh_from_db()
        self.assertEqual(self.copy1.trang_thai, "DangMuon")

        ct = phieu.chi_tiet_list.first()
        # Trả trễ 3 ngày so với han_tra
        returned = return_book_item(
            chi_tiet_id=ct.pk,
            tinh_trang_khi_tra="Tot",
            return_date=phieu.han_tra + timedelta(days=3),
        )
        self.assertEqual(returned.tien_phat, Decimal("15000.00"))
        self.copy1.refresh_from_db()
        phieu.refresh_from_db()
        self.assertEqual(self.copy1.trang_thai, "CoSan")
        self.assertEqual(phieu.trang_thai, "HoanTat")


class ApplicationAndSecurityTests(TestCase):
    def setUp(self):
        call_command("seed_data", benchmark_books=50)
        self.staff = User.objects.get(username="thuthu_demo")
        self.reader = User.objects.get(username="sinhvien_demo")

    def test_seed_is_idempotent_and_passwords_hashed(self):
        before = DauSach.objects.count()
        call_command("seed_data", benchmark_books=50)
        self.assertEqual(DauSach.objects.count(), before)
        self.assertNotEqual(self.staff.password, "DemoAdmin@2026")
        self.assertTrue(self.staff.check_password("DemoAdmin@2026"))

    def test_security_anonymous_and_role_separation(self):
        # Ẩn danh truy cập trang quản trị -> redirect login
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp.url)

        # Độc giả thường không được vào trang thủ thư -> 403 Forbidden
        self.client.force_login(self.reader)
        resp_staff = self.client.get(reverse("member_list"))
        self.assertEqual(resp_staff.status_code, 403)

        # Độc giả thường xem được lịch sử mượn của chính mình
        resp_my = self.client.get(reverse("my_loans"))
        self.assertEqual(resp_my.status_code, 200)
        self.assertContains(resp_my, "SV2023001")

    def test_staff_crud_search_and_loan_flow(self):
        self.client.force_login(self.staff)

        # Tìm kiếm sách
        resp_search = self.client.get(reverse("book_list"), {"q": "Elmasri"})
        self.assertEqual(resp_search.status_code, 200)
        self.assertContains(resp_search, "Fundamentals of Database Systems")

        # 404 khi không tìm thấy
        self.assertEqual(self.client.get(reverse("book_detail", args=[999999])).status_code, 404)

        # Thêm đầu sách mới
        tl = TheLoai.objects.first()
        nxb = NhaXuatBan.objects.first()
        resp_create = self.client.post(
            reverse("book_create"),
            {
                "isbn": "9780123456789",
                "tieu_de": "Sách Kiểm Thử Mới",
                "tac_gia": "Nguyễn Kiểm Thử",
                "nam_xuat_ban": 2025,
                "the_loai": tl.pk,
                "nha_xuat_ban": nxb.pk,
                "ngon_ngu": "Tieng Viet",
                "ke_sach": "B2-01",
            },
        )
        self.assertEqual(resp_create.status_code, 302)
        new_book = DauSach.objects.get(isbn="9780123456789")

        # Thêm bản sao và lập phiếu mượn qua web
        self.client.post(
            reverse("copy_create", args=[new_book.pk]),
            {
                "ma_vach": "TEST-BC-999",
                "tinh_trang": "Moi",
                "trang_thai": "CoSan",
                "ngay_nhap": date.today().isoformat(),
            },
        )
        new_copy = BanSaoSach.objects.get(ma_vach="TEST-BC-999")
        member = DocGia.objects.get(ma_so_the="SV2023001")

        resp_loan = self.client.post(
            reverse("loan_create"),
            {
                "doc_gia": member.pk,
                "han_tra": (date.today() + timedelta(days=10)).isoformat(),
                "ban_sao_ids": [new_copy.pk],
                "ghi_chu": "Test mượn qua giao diện",
            },
        )
        self.assertEqual(resp_loan.status_code, 302)
        new_copy.refresh_from_db()
        self.assertEqual(new_copy.trang_thai, "DangMuon")

    def test_chapter17_textbook_example6_and_live_demo_view(self):
        # Đối chiếu chính xác Ví dụ 6 (trang 624 sách Elmasri & Navathe 7th Ed.)
        metrics = calculate_chapter17_metrics(
            block_size=512,
            record_size=150,
            num_records=30000,
            key_size=9,
            block_ptr_size=6,
            record_ptr_size=7,
        )
        # Đối chiếu Ví dụ 6 (tr. 624 sách Elmasri & Navathe 7th Ed.):
        # B-tree exact: (24*6) + (23*(9+7)) = 144 + 368 = 512 <= 512 => p = 24
        # B+-tree internal: (34*6) + (33*9) = 501 <= 512 => p = 34
        # B+-tree leaf: (31*(7+9)) + 6 = 502 <= 512 => p_leaf = 31
        self.assertEqual(metrics["p_btree"], 24)
        self.assertEqual(metrics["p_bplus_internal"], 34)
        self.assertEqual(metrics["p_bplus_leaf"], 31)

        self.client.force_login(self.staff)
        resp = self.client.get(reverse("chapter17_demo"), {"author_prefix": "Ramez"})
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "EXPLAIN")

    def test_security_and_validation_fixes(self):
        self.client.force_login(self.staff)

        # 1. Năm xuất bản ngoài [1900, 2100] phải trả về lỗi form 200 (không crash 500 IntegrityError)
        tl = TheLoai.objects.first()
        nxb = NhaXuatBan.objects.first()
        resp_bad_year = self.client.post(
            reverse("book_create"),
            {
                "isbn": "9780123450000",
                "tieu_de": "Sách năm không hợp lệ",
                "tac_gia": "Tác giả X",
                "nam_xuat_ban": 1800,
                "the_loai": tl.pk,
                "nha_xuat_ban": nxb.pk,
                "ngon_ngu": "Tiếng Việt",
                "ke_sach": "A1-01",
            },
        )
        self.assertEqual(resp_bad_year.status_code, 200)
        self.assertFalse(DauSach.objects.filter(isbn="9780123450000").exists())

        # 2. Cross-loan return IDOR phải bị từ chối khi item không thuộc phiếu mượn trên URL
        loans = list(PhieuMuon.objects.order_by("pk")[:2])
        self.assertGreaterEqual(len(loans), 2)
        loan_a, loan_b = loans[0], loans[1]
        item_b = loan_b.chi_tiet_list.filter(ngay_tra_thuc_te__isnull=True).first()
        if item_b:
            self.client.post(
                reverse("loan_return_item", args=[loan_a.pk, item_b.pk]),
                {"tinh_trang_khi_tra": "Tot"},
            )
            item_b.refresh_from_db()
            self.assertIsNone(item_b.ngay_tra_thuc_te)

        # 3. catalog_manage không bị 500 khi id xóa không phải số nguyên
        resp_bad_del = self.client.post(
            reverse("catalog_manage"),
            {"action": "del_khoa", "id": "not-an-int"},
        )
        self.assertEqual(resp_bad_del.status_code, 302)

        # 4. Copy đang được mượn không cho phép sửa trạng thái thủ công về CoSan qua copy_edit
        borrowed_copy = BanSaoSach.objects.filter(trang_thai="DangMuon").first()
        if borrowed_copy:
            resp_copy_edit = self.client.post(
                reverse("copy_edit", args=[borrowed_copy.pk]),
                {
                    "ma_vach": borrowed_copy.ma_vach,
                    "tinh_trang": borrowed_copy.tinh_trang,
                    "trang_thai": "CoSan",
                    "ngay_nhap": borrowed_copy.ngay_nhap.isoformat(),
                },
            )
            self.assertEqual(resp_copy_edit.status_code, 200)
            borrowed_copy.refresh_from_db()
            self.assertEqual(borrowed_copy.trang_thai, "DangMuon")

        # 5. Filter Quá hạn ở loan_list bao gồm cả phiếu quá ngày hẹn nhưng trang_thai vẫn là DangMuon
        member = DocGia.objects.get(ma_so_the="SV2023001")
        avail_copy = BanSaoSach.objects.filter(trang_thai="CoSan").first()
        if avail_copy:
            past_loan = PhieuMuon.objects.create(
                doc_gia=member,
                ngay_muon=date.today() - timedelta(days=20),
                han_tra=date.today() - timedelta(days=5),
                trang_thai="DangMuon",
            )
            ChiTietMuonTra.objects.create(phieu_muon=past_loan, ban_sao=avail_copy)
            resp_overdue = self.client.get(reverse("loan_list"), {"status": "QuaHan"})
            self.assertEqual(resp_overdue.status_code, 200)
            self.assertContains(resp_overdue, f"#{past_loan.ma_phieu}")

        # 6. Độc giả thường vào trang staff nhận HTTP 403 với template đã style
        self.client.force_login(self.reader)
        resp_403 = self.client.get(reverse("dashboard"))
        self.assertEqual(resp_403.status_code, 403)
        self.assertContains(resp_403, "403", status_code=403)

        # 7. Favicon SVG trả về HTTP 200 (tránh lỗi 404 trên trình duyệt)
        resp_fav = self.client.get("/favicon.ico")
        self.assertEqual(resp_fav.status_code, 200)
