from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Khoa(models.Model):
    ma_khoa = models.AutoField(primary_key=True)
    ten_khoa = models.CharField("Tên khoa", max_length=120, unique=True)
    van_phong = models.CharField("Văn phòng", max_length=100, blank=True, null=True)

    class Meta:
        db_table = "khoa"
        ordering = ["ten_khoa"]
        verbose_name = "Khoa"
        verbose_name_plural = "Khoa"

    def __str__(self):
        return self.ten_khoa


class DocGia(models.Model):
    LOAI_CHOICES = [
        ("SinhVien", "Sinh viên"),
        ("GiangVien", "Giảng viên"),
    ]
    TRANG_THAI_CHOICES = [
        ("HoatDong", "Hoạt động"),
        ("BiKhoa", "Bị khóa"),
    ]

    ma_doc_gia = models.AutoField(primary_key=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="doc_gia",
        verbose_name="Tài khoản liên kết",
    )
    ma_so_the = models.CharField("Mã số thẻ", max_length=20, unique=True)
    ho_ten = models.CharField("Họ và tên", max_length=120)
    email = models.EmailField("Email", max_length=150, unique=True)
    so_dien_thoai = models.CharField("Số điện thoại", max_length=20, blank=True, null=True)
    loai_doc_gia = models.CharField(
        "Loại độc giả", max_length=20, choices=LOAI_CHOICES, default="SinhVien"
    )
    khoa = models.ForeignKey(
        Khoa,
        on_delete=models.PROTECT,
        db_column="ma_khoa",
        related_name="doc_gia_list",
        verbose_name="Khoa",
    )
    ngay_dang_ky = models.DateField("Ngày đăng ký", default=timezone.localdate)
    trang_thai = models.CharField(
        "Trạng thái thẻ", max_length=20, choices=TRANG_THAI_CHOICES, default="HoatDong"
    )

    class Meta:
        db_table = "doc_gia"
        ordering = ["ma_so_the"]
        verbose_name = "Độc giả"
        verbose_name_plural = "Độc giả"
        indexes = [
            models.Index(fields=["khoa", "trang_thai"], name="idx_doc_gia_khoa_tt"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(loai_doc_gia__in=["SinhVien", "GiangVien"]),
                name="chk_doc_gia_loai",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=["HoatDong", "BiKhoa"]),
                name="chk_doc_gia_trang_thai",
            ),
        ]

    def __str__(self):
        return f"{self.ma_so_the} - {self.ho_ten}"


class TheLoai(models.Model):
    ma_the_loai = models.AutoField(primary_key=True)
    ten_the_loai = models.CharField("Tên thể loại", max_length=100, unique=True)
    mo_ta = models.TextField("Mô tả", blank=True, null=True)

    class Meta:
        db_table = "the_loai"
        ordering = ["ten_the_loai"]
        verbose_name = "Thể loại"
        verbose_name_plural = "Thể loại"

    def __str__(self):
        return self.ten_the_loai


class NhaXuatBan(models.Model):
    ma_nxb = models.AutoField(primary_key=True)
    ten_nxb = models.CharField("Tên nhà xuất bản", max_length=150, unique=True)
    dia_chi = models.CharField("Địa chỉ", max_length=255, blank=True, null=True)
    website = models.URLField("Website", max_length=200, blank=True, null=True)

    class Meta:
        db_table = "nha_xuat_ban"
        ordering = ["ten_nxb"]
        verbose_name = "Nhà xuất bản"
        verbose_name_plural = "Nhà xuất bản"

    def __str__(self):
        return self.ten_nxb


class DauSach(models.Model):
    ma_dau_sach = models.AutoField(primary_key=True)
    isbn = models.CharField("ISBN", max_length=20, unique=True)
    tieu_de = models.CharField("Tiêu đề", max_length=255)
    tac_gia = models.CharField("Tác giả", max_length=200)
    nam_xuat_ban = models.SmallIntegerField("Năm xuất bản")
    the_loai = models.ForeignKey(
        TheLoai,
        on_delete=models.PROTECT,
        db_column="ma_the_loai",
        related_name="dau_sach_list",
        verbose_name="Thể loại",
    )
    nha_xuat_ban = models.ForeignKey(
        NhaXuatBan,
        on_delete=models.PROTECT,
        db_column="ma_nxb",
        related_name="dau_sach_list",
        verbose_name="Nhà xuất bản",
    )
    ngon_ngu = models.CharField("Ngôn ngữ", max_length=50, default="Tieng Viet")
    ke_sach = models.CharField("Kệ sách", max_length=30, default="A1-01")

    class Meta:
        db_table = "dau_sach"
        ordering = ["tieu_de"]
        verbose_name = "Đầu sách"
        verbose_name_plural = "Đầu sách"
        indexes = [
            models.Index(fields=["tac_gia"], name="idx_dau_sach_tac_gia"),
            models.Index(fields=["the_loai", "nam_xuat_ban"], name="idx_dau_sach_tl_nam"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(nam_xuat_ban__gte=1900, nam_xuat_ban__lte=2100),
                name="chk_dau_sach_nam",
            ),
        ]

    def __str__(self):
        return f"{self.tieu_de} ({self.isbn})"


class BanSaoSach(models.Model):
    TINH_TRANG_CHOICES = [
        ("Moi", "Mới"),
        ("Tot", "Tốt"),
        ("Cu", "Cũ"),
        ("HuHong", "Hư hỏng"),
    ]
    TRANG_THAI_CHOICES = [
        ("CoSan", "Có sẵn"),
        ("DangMuon", "Đang mượn"),
        ("Mat", "Mất"),
    ]

    ma_ban_sao = models.AutoField(primary_key=True)
    dau_sach = models.ForeignKey(
        DauSach,
        on_delete=models.PROTECT,
        db_column="ma_dau_sach",
        related_name="ban_sao_list",
        verbose_name="Đầu sách",
    )
    ma_vach = models.CharField("Mã vạch", max_length=30, unique=True)
    tinh_trang = models.CharField(
        "Tình trạng", max_length=20, choices=TINH_TRANG_CHOICES, default="Moi"
    )
    trang_thai = models.CharField(
        "Trạng thái", max_length=20, choices=TRANG_THAI_CHOICES, default="CoSan"
    )
    ngay_nhap = models.DateField("Ngày nhập", default=timezone.localdate)

    class Meta:
        db_table = "ban_sao_sach"
        ordering = ["ma_vach"]
        verbose_name = "Bản sao sách"
        verbose_name_plural = "Bản sao sách"
        indexes = [
            models.Index(fields=["dau_sach", "trang_thai"], name="idx_ban_sao_ds_tt"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(tinh_trang__in=["Moi", "Tot", "Cu", "HuHong"]),
                name="chk_ban_sao_tinh_trang",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=["CoSan", "DangMuon", "Mat"]),
                name="chk_ban_sao_trang_thai",
            ),
        ]

    def __str__(self):
        return f"{self.ma_vach} - {self.dau_sach.tieu_de}"


class PhieuMuon(models.Model):
    TRANG_THAI_CHOICES = [
        ("DangMuon", "Đang mượn"),
        ("DaTraMotPhan", "Đã trả một phần"),
        ("HoanTat", "Hoàn tất"),
        ("QuaHan", "Quá hạn"),
    ]

    ma_phieu = models.AutoField(primary_key=True)
    doc_gia = models.ForeignKey(
        DocGia,
        on_delete=models.PROTECT,
        db_column="ma_doc_gia",
        related_name="phieu_muon_list",
        verbose_name="Độc giả",
    )
    nguoi_lap = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="nguoi_lap_id",
        related_name="phieu_muon_da_lap",
        verbose_name="Thủ thư lập phiếu",
    )
    ngay_muon = models.DateField("Ngày mượn", default=timezone.localdate)
    han_tra = models.DateField("Hạn trả")
    trang_thai = models.CharField(
        "Trạng thái", max_length=20, choices=TRANG_THAI_CHOICES, default="DangMuon"
    )
    ghi_chu = models.TextField("Ghi chú", blank=True, null=True)

    class Meta:
        db_table = "phieu_muon"
        ordering = ["-ngay_muon", "-ma_phieu"]
        verbose_name = "Phiếu mượn"
        verbose_name_plural = "Phiếu mượn"
        indexes = [
            models.Index(fields=["trang_thai", "han_tra"], name="idx_pm_tt_han_tra"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(han_tra__gte=models.F("ngay_muon")),
                name="chk_phieu_muon_han_tra",
            ),
            models.CheckConstraint(
                condition=Q(trang_thai__in=["DangMuon", "DaTraMotPhan", "HoanTat", "QuaHan"]),
                name="chk_phieu_muon_trang_thai",
            ),
        ]

    def __str__(self):
        return f"Phiếu #{self.ma_phieu} - {self.doc_gia.ho_ten}"


class ChiTietMuonTra(models.Model):
    ma_chi_tiet = models.AutoField(primary_key=True)
    phieu_muon = models.ForeignKey(
        PhieuMuon,
        on_delete=models.CASCADE,
        db_column="ma_phieu",
        related_name="chi_tiet_list",
        verbose_name="Phiếu mượn",
    )
    ban_sao = models.ForeignKey(
        BanSaoSach,
        on_delete=models.PROTECT,
        db_column="ma_ban_sao",
        related_name="chi_tiet_list",
        verbose_name="Bản sao sách",
    )
    ngay_tra_thuc_te = models.DateField("Ngày trả thực tế", null=True, blank=True)
    tien_phat = models.DecimalField("Tiền phạt (VNĐ)", max_digits=10, decimal_places=2, default=0)
    tinh_trang_khi_tra = models.CharField("Tình trạng khi trả", max_length=50, blank=True, null=True)

    class Meta:
        db_table = "chi_tiet_muon_tra"
        verbose_name = "Chi tiết mượn trả"
        verbose_name_plural = "Chi tiết mượn trả"
        indexes = [
            models.Index(fields=["ngay_tra_thuc_te"], name="idx_ct_chua_tra"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["phieu_muon", "ban_sao"],
                name="uq_chi_tiet_phieu_ban_sao",
            ),
            models.CheckConstraint(
                condition=Q(tien_phat__gte=0),
                name="chk_chi_tiet_tien_phat",
            ),
        ]

    def __str__(self):
        return f"CT #{self.ma_chi_tiet} (Phiếu {self.phieu_muon_id} - {self.ban_sao.ma_vach})"
