from datetime import timedelta
from django import forms
from django.utils import timezone
from .models import BanSaoSach, ChiTietMuonTra, DauSach, DocGia, Khoa, NhaXuatBan, TheLoai


class BootstrapModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = "form-select" if isinstance(field.widget, forms.Select) else "form-control"
            existing = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = f"{existing} {css}".strip()


class DauSachForm(BootstrapModelForm):
    class Meta:
        model = DauSach
        fields = [
            "isbn",
            "tieu_de",
            "tac_gia",
            "nam_xuat_ban",
            "the_loai",
            "nha_xuat_ban",
            "ngon_ngu",
            "ke_sach",
        ]
        widgets = {
            "isbn": forms.TextInput(attrs={"placeholder": "VD: 9780133970777"}),
            "tieu_de": forms.TextInput(attrs={"placeholder": "Nhập nhan đề đầy đủ..."}),
            "tac_gia": forms.TextInput(attrs={"placeholder": "VD: Ramez Elmasri, Shamkant B. Navathe"}),
            "nam_xuat_ban": forms.NumberInput(attrs={"min": 1900, "max": 2100, "placeholder": "VD: 2024"}),
            "ngon_ngu": forms.TextInput(attrs={"placeholder": "Tiếng Việt / Tiếng Anh"}),
            "ke_sach": forms.TextInput(attrs={"placeholder": "VD: CSDL-01"}),
        }

    def clean_nam_xuat_ban(self):
        year = self.cleaned_data.get("nam_xuat_ban")
        if year is not None and (year < 1900 or year > 2100):
            raise forms.ValidationError("Năm xuất bản phải nằm trong khoảng từ 1900 đến 2100.")
        return year


class BanSaoSachForm(BootstrapModelForm):
    class Meta:
        model = BanSaoSach
        fields = ["ma_vach", "tinh_trang", "trang_thai", "ngay_nhap"]
        widgets = {
            "ma_vach": forms.TextInput(attrs={"placeholder": "VD: LIB-0009-A"}),
            "ngay_nhap": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ngay_nhap"].input_formats = ["%Y-%m-%d"]
        self._has_active_loan = False
        if self.instance and self.instance.pk:
            self._has_active_loan = ChiTietMuonTra.objects.filter(
                ban_sao=self.instance, ngay_tra_thuc_te__isnull=True
            ).exists()
        if not self._has_active_loan:
            # Không cho phép tạo/đặt trạng thái Đang mượn thủ công khi không có phiếu mượn
            self.fields["trang_thai"].choices = [
                choice for choice in BanSaoSach.TRANG_THAI_CHOICES if choice[0] != "DangMuon"
            ]

    def clean_trang_thai(self):
        trang_thai = self.cleaned_data.get("trang_thai")
        if self._has_active_loan and trang_thai != "DangMuon":
            raise forms.ValidationError(
                "Bản sao đang nằm trong phiếu mượn chưa trả. Vui lòng thực hiện trả sách trong mục Mượn – Trả."
            )
        if not self._has_active_loan and trang_thai == "DangMuon":
            raise forms.ValidationError(
                "Không thể đặt trạng thái Đang mượn thủ công. Vui lòng lập phiếu mượn chính thức."
            )
        return trang_thai


class DocGiaForm(BootstrapModelForm):
    class Meta:
        model = DocGia
        fields = [
            "ma_so_the",
            "ho_ten",
            "email",
            "so_dien_thoai",
            "loai_doc_gia",
            "khoa",
            "ngay_dang_ky",
            "trang_thai",
        ]
        widgets = {
            "ma_so_the": forms.TextInput(attrs={"placeholder": "VD: SV2025001 hoặc GV1002"}),
            "ho_ten": forms.TextInput(attrs={"placeholder": "Họ và tên đầy đủ..."}),
            "email": forms.EmailInput(attrs={"placeholder": "ten@example.edu.vn"}),
            "so_dien_thoai": forms.TextInput(attrs={"placeholder": "VD: 0901234567"}),
            "ngay_dang_ky": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ngay_dang_ky"].input_formats = ["%Y-%m-%d"]


class KhoaForm(BootstrapModelForm):
    class Meta:
        model = Khoa
        fields = ["ten_khoa", "van_phong"]
        widgets = {
            "ten_khoa": forms.TextInput(attrs={"placeholder": "VD: Khoa Kỹ thuật Phần mềm"}),
            "van_phong": forms.TextInput(attrs={"placeholder": "VD: Nhà B2 - P.204"}),
        }


class TheLoaiForm(BootstrapModelForm):
    class Meta:
        model = TheLoai
        fields = ["ten_the_loai", "mo_ta"]
        widgets = {
            "ten_the_loai": forms.TextInput(attrs={"placeholder": "VD: Hệ điều hành"}),
            "mo_ta": forms.Textarea(attrs={"rows": 2, "placeholder": "Mô tả ngắn phạm vi chủ đề..."}),
        }


class NhaXuatBanForm(BootstrapModelForm):
    class Meta:
        model = NhaXuatBan
        fields = ["ten_nxb", "dia_chi", "website"]
        widgets = {
            "ten_nxb": forms.TextInput(attrs={"placeholder": "VD: MIT Press"}),
            "dia_chi": forms.TextInput(attrs={"placeholder": "Thành phố, Quốc gia"}),
            "website": forms.URLInput(attrs={"placeholder": "https://..."}),
        }


class MemberChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        status_note = " [BỊ KHÓA]" if obj.trang_thai != "HoatDong" else ""
        active = getattr(obj, "dang_muon", 0)
        return f"{obj.ma_so_the} — {obj.ho_ten} ({obj.khoa.ten_khoa} • Đang giữ {active}/5){status_note}"


class LoanCreateForm(forms.Form):
    doc_gia = MemberChoiceField(
        label="Độc giả",
        empty_label="-- Chọn độc giả --",
        queryset=DocGia.objects.select_related("khoa").order_by("ma_so_the"),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    han_tra = forms.DateField(
        label="Hạn trả",
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}, format="%Y-%m-%d"),
    )
    ban_sao_ids = forms.ModelMultipleChoiceField(
        label="Chọn bản sao sách có sẵn (tối đa 5 cuốn)",
        queryset=BanSaoSach.objects.select_related("dau_sach", "dau_sach__the_loai")
        .filter(trang_thai="CoSan")
        .exclude(tinh_trang="HuHong")
        .order_by("ma_vach"),
        widget=forms.CheckboxSelectMultiple,
    )
    ghi_chu = forms.CharField(
        label="Ghi chú",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "class": "form-control", "placeholder": "Ghi chú thêm cho phiếu mượn (nếu có)..."}),
    )

    def __init__(self, *args, **kwargs):
        from django.db.models import Count, Q

        super().__init__(*args, **kwargs)
        today = timezone.localdate()
        self.fields["doc_gia"].queryset = (
            DocGia.objects.select_related("khoa")
            .annotate(
                dang_muon=Count(
                    "phieu_muon_list__chi_tiet_list",
                    filter=Q(phieu_muon_list__chi_tiet_list__ngay_tra_thuc_te__isnull=True),
                )
            )
            .order_by("trang_thai", "ma_so_the")
        )
        self.fields["han_tra"].widget.attrs["min"] = today.isoformat()
        if not self.is_bound and not self.initial.get("han_tra"):
            self.fields["han_tra"].initial = today + timedelta(days=14)


class IndexCalculatorForm(forms.Form):
    block_size = forms.IntegerField(
        label="Kích thước block B (bytes)", min_value=128, max_value=65536, initial=4096
    )
    record_size = forms.IntegerField(
        label="Kích thước bản ghi R (bytes)", min_value=8, max_value=8192, initial=150
    )
    num_records = forms.IntegerField(
        label="Tổng số bản ghi r", min_value=1, max_value=100_000_000, initial=300000
    )
    key_size = forms.IntegerField(
        label="Kích thước trường khóa V (bytes)", min_value=1, max_value=512, initial=9
    )
    block_ptr_size = forms.IntegerField(
        label="Kích thước con trỏ block P (bytes)", min_value=1, max_value=64, initial=6
    )
    record_ptr_size = forms.IntegerField(
        label="Kích thước con trỏ bản ghi Pr (bytes)", min_value=1, max_value=64, initial=7
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs["class"] = "form-control"
