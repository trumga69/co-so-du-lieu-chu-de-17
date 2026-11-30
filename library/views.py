from decimal import Decimal
import math

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, DecimalField, ProtectedError, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    BanSaoSachForm,
    DauSachForm,
    DocGiaForm,
    IndexCalculatorForm,
    KhoaForm,
    LoanCreateForm,
    NhaXuatBanForm,
    TheLoaiForm,
)
from .models import (
    BanSaoSach,
    ChiTietMuonTra,
    DauSach,
    DocGia,
    Khoa,
    NhaXuatBan,
    PhieuMuon,
    TheLoai,
)
from .services import (
    LATE_FEE_PER_DAY,
    LibraryBusinessError,
    calculate_chapter17_metrics,
    create_loan_transaction,
    return_book_item,
    run_chapter17_live_benchmark,
)


def is_staff_user(user) -> bool:
    return user.is_authenticated and user.is_staff


def staff_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff:
            return render(
                request,
                "403.html",
                {"message": "Bạn không có quyền truy cập chức năng thủ thư/quản trị."},
                status=403,
            )
        return view_func(request, *args, **kwargs)

    return _wrapped


def _parse_int_id(raw_value):
    if raw_value is None:
        return None
    val = str(raw_value).strip()
    return int(val) if val.isdigit() else None


def home(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect("dashboard")
    return redirect("book_list")


@staff_required
def dashboard(request):
    today = timezone.localdate()
    total_copies = BanSaoSach.objects.count()
    available_copies = BanSaoSach.objects.filter(trang_thai="CoSan").count()
    borrowed_copies = BanSaoSach.objects.filter(trang_thai="DangMuon").count()
    lost_copies = BanSaoSach.objects.filter(trang_thai="Mat").count()
    total_fines = (
        ChiTietMuonTra.objects.aggregate(
            total=Coalesce(
                Sum("tien_phat"),
                Value(0, output_field=DecimalField(max_digits=12, decimal_places=2)),
            )
        )["total"]
        or Decimal("0")
    )

    stats = {
        "total_books": DauSach.objects.count(),
        "total_copies": total_copies,
        "available_copies": available_copies,
        "borrowed_copies": borrowed_copies,
        "lost_copies": lost_copies,
        "active_members": DocGia.objects.filter(trang_thai="HoatDong").count(),
        "locked_members": DocGia.objects.filter(trang_thai="BiKhoa").count(),
        "total_members": DocGia.objects.count(),
        "overdue_loans": PhieuMuon.objects.filter(
            han_tra__lt=today,
            chi_tiet_list__ngay_tra_thuc_te__isnull=True,
        )
        .distinct()
        .count(),
        "active_loans": PhieuMuon.objects.filter(
            chi_tiet_list__ngay_tra_thuc_te__isnull=True
        )
        .distinct()
        .count(),
        "total_fines": total_fines,
    }
    recent_loans = (
        PhieuMuon.objects.select_related("doc_gia", "doc_gia__khoa", "nguoi_lap")
        .annotate(
            so_sach=Count("chi_tiet_list"),
            chua_tra=Count("chi_tiet_list", filter=Q(chi_tiet_list__ngay_tra_thuc_te__isnull=True)),
        )
        .order_by("-ngay_muon", "-ma_phieu")[:8]
    )
    top_categories = (
        TheLoai.objects.annotate(so_dau_sach=Count("dau_sach_list", distinct=True))
        .order_by("-so_dau_sach", "ten_the_loai")[:5]
    )
    return render(
        request,
        "library/dashboard.html",
        {
            "stats": stats,
            "recent_loans": recent_loans,
            "top_categories": top_categories,
            "today": today,
        },
    )


def book_list(request):
    q = request.GET.get("q", "").strip()
    the_loai_id = request.GET.get("the_loai", "").strip()
    nxb_id = request.GET.get("nxb", "").strip()
    only_available = request.GET.get("available", "") == "1"
    sort = request.GET.get("sort", "featured").strip()

    sort_map = {
        "featured": ("-ban_co_san", "-tong_ban_sao", "tieu_de"),
        "title": ("tieu_de",),
        "author": ("tac_gia", "tieu_de"),
        "year_desc": ("-nam_xuat_ban", "tieu_de"),
        "available_desc": ("-ban_co_san", "tieu_de"),
    }
    if sort not in sort_map:
        sort = "featured"

    qs = (
        DauSach.objects.select_related("the_loai", "nha_xuat_ban")
        .annotate(
            tong_ban_sao=Count("ban_sao_list", distinct=True),
            ban_co_san=Count("ban_sao_list", filter=Q(ban_sao_list__trang_thai="CoSan"), distinct=True),
        )
        .order_by(*sort_map[sort])
    )

    if q:
        qs = qs.filter(Q(tieu_de__icontains=q) | Q(tac_gia__icontains=q) | Q(isbn__icontains=q))
    if the_loai_id.isdigit():
        qs = qs.filter(the_loai_id=int(the_loai_id))
    if nxb_id.isdigit():
        qs = qs.filter(nha_xuat_ban_id=int(nxb_id))
    if only_available:
        qs = qs.filter(ban_co_san__gt=0)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    has_filters = any([q, the_loai_id, nxb_id, only_available])

    return render(
        request,
        "library/book_list.html",
        {
            "page_obj": page_obj,
            "the_loai_list": TheLoai.objects.all(),
            "nxb_list": NhaXuatBan.objects.all(),
            "q": q,
            "selected_the_loai": the_loai_id,
            "selected_nxb": nxb_id,
            "only_available": only_available,
            "selected_sort": sort,
            "has_filters": has_filters,
        },
    )


def book_detail(request, pk: int):
    book = get_object_or_404(DauSach.objects.select_related("the_loai", "nha_xuat_ban"), pk=pk)
    copies = list(book.ban_sao_list.all().order_by("ma_vach"))
    available_count = sum(1 for c in copies if c.trang_thai == "CoSan")
    borrowed_count = sum(1 for c in copies if c.trang_thai == "DangMuon")
    lost_count = sum(1 for c in copies if c.trang_thai == "Mat")

    loan_history = []
    if request.user.is_authenticated and request.user.is_staff:
        loan_history = (
            ChiTietMuonTra.objects.select_related("phieu_muon", "phieu_muon__doc_gia", "ban_sao")
            .filter(ban_sao__dau_sach=book)
            .order_by("-phieu_muon__ngay_muon", "-ma_chi_tiet")[:8]
        )

    return render(
        request,
        "library/book_detail.html",
        {
            "book": book,
            "copies": copies,
            "available_count": available_count,
            "borrowed_count": borrowed_count,
            "lost_count": lost_count,
            "loan_history": loan_history,
        },
    )


@staff_required
def book_create(request):
    if request.method == "POST":
        form = DauSachForm(request.POST)
        if form.is_valid():
            book = form.save()
            messages.success(request, f"Đã thêm đầu sách '{book.tieu_de}'.")
            return redirect("book_detail", pk=book.pk)
    else:
        form = DauSachForm()
    return render(request, "library/book_form.html", {"form": form, "title": "Thêm đầu sách mới"})


@staff_required
def book_edit(request, pk: int):
    book = get_object_or_404(DauSach, pk=pk)
    if request.method == "POST":
        form = DauSachForm(request.POST, instance=book)
        if form.is_valid():
            form.save()
            messages.success(request, f"Đã cập nhật đầu sách '{book.tieu_de}'.")
            return redirect("book_detail", pk=book.pk)
    else:
        form = DauSachForm(instance=book)
    return render(request, "library/book_form.html", {"form": form, "book": book, "title": "Cập nhật đầu sách"})


@staff_required
@require_POST
def book_delete(request, pk: int):
    book = get_object_or_404(DauSach, pk=pk)
    try:
        title = book.tieu_de
        book.delete()
        messages.success(request, f"Đã xóa đầu sách '{title}'.")
        return redirect("book_list")
    except ProtectedError:
        messages.error(request, "Không thể xóa đầu sách vì vẫn còn bản sao sách thuộc đầu sách này.")
        return redirect("book_detail", pk=book.pk)


@staff_required
def copy_create(request, book_pk: int):
    book = get_object_or_404(DauSach, pk=book_pk)
    if request.method == "POST":
        form = BanSaoSachForm(request.POST)
        if form.is_valid():
            copy_obj = form.save(commit=False)
            copy_obj.dau_sach = book
            copy_obj.save()
            messages.success(request, f"Đã thêm bản sao '{copy_obj.ma_vach}'.")
            return redirect("book_detail", pk=book.pk)
    else:
        form = BanSaoSachForm()
    return render(request, "library/copy_form.html", {"form": form, "book": book, "title": "Thêm bản sao sách"})


@staff_required
def copy_edit(request, pk: int):
    copy_obj = get_object_or_404(BanSaoSach.objects.select_related("dau_sach"), pk=pk)
    if request.method == "POST":
        form = BanSaoSachForm(request.POST, instance=copy_obj)
        if form.is_valid():
            form.save()
            messages.success(request, f"Đã cập nhật bản sao '{copy_obj.ma_vach}'.")
            return redirect("book_detail", pk=copy_obj.dau_sach_id)
    else:
        form = BanSaoSachForm(instance=copy_obj)
    return render(
        request,
        "library/copy_form.html",
        {"form": form, "book": copy_obj.dau_sach, "copy_obj": copy_obj, "title": "Cập nhật bản sao"},
    )


@staff_required
@require_POST
def copy_delete(request, pk: int):
    copy_obj = get_object_or_404(BanSaoSach.objects.select_related("dau_sach"), pk=pk)
    book_pk = copy_obj.dau_sach_id
    try:
        barcode = copy_obj.ma_vach
        copy_obj.delete()
        messages.success(request, f"Đã xóa bản sao '{barcode}'.")
    except ProtectedError:
        messages.error(request, "Không thể xóa bản sao vì đã phát sinh lịch sử mượn – trả.")
    return redirect("book_detail", pk=book_pk)


@staff_required
def member_list(request):
    q = request.GET.get("q", "").strip()
    khoa_id = request.GET.get("khoa", "").strip()
    trang_thai = request.GET.get("trang_thai", "").strip()

    qs = DocGia.objects.select_related("khoa").annotate(
        dang_muon=Count(
            "phieu_muon_list__chi_tiet_list",
            filter=Q(phieu_muon_list__chi_tiet_list__ngay_tra_thuc_te__isnull=True),
        )
    )
    if q:
        qs = qs.filter(Q(ma_so_the__icontains=q) | Q(ho_ten__icontains=q) | Q(email__icontains=q))
    if khoa_id.isdigit():
        qs = qs.filter(khoa_id=int(khoa_id))
    if trang_thai in ("HoatDong", "BiKhoa"):
        qs = qs.filter(trang_thai=trang_thai)

    paginator = Paginator(qs.order_by("ma_so_the"), 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    summary = {
        "total": DocGia.objects.count(),
        "active": DocGia.objects.filter(trang_thai="HoatDong").count(),
        "locked": DocGia.objects.filter(trang_thai="BiKhoa").count(),
    }

    return render(
        request,
        "library/member_list.html",
        {
            "page_obj": page_obj,
            "khoa_list": Khoa.objects.all(),
            "q": q,
            "selected_khoa": khoa_id,
            "selected_trang_thai": trang_thai,
            "summary": summary,
        },
    )


@staff_required
def member_create(request):
    if request.method == "POST":
        form = DocGiaForm(request.POST)
        if form.is_valid():
            member = form.save()
            messages.success(request, f"Đã thêm độc giả '{member.ho_ten}' ({member.ma_so_the}).")
            return redirect("member_list")
    else:
        form = DocGiaForm()
    return render(request, "library/member_form.html", {"form": form, "title": "Thêm độc giả mới"})


@staff_required
def member_edit(request, pk: int):
    member = get_object_or_404(DocGia, pk=pk)
    if request.method == "POST":
        form = DocGiaForm(request.POST, instance=member)
        if form.is_valid():
            form.save()
            messages.success(request, f"Đã cập nhật thông tin độc giả '{member.ho_ten}'.")
            return redirect("member_list")
    else:
        form = DocGiaForm(instance=member)
    return render(
        request,
        "library/member_form.html",
        {"form": form, "member": member, "title": "Cập nhật độc giả"},
    )


@staff_required
@require_POST
def member_delete(request, pk: int):
    member = get_object_or_404(DocGia, pk=pk)
    try:
        name = member.ho_ten
        member.delete()
        messages.success(request, f"Đã xóa độc giả '{name}'.")
    except ProtectedError:
        messages.error(request, "Không thể xóa độc giả vì đã phát sinh lịch sử phiếu mượn.")
    return redirect("member_list")


@staff_required
def loan_list(request):
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()
    today = timezone.localdate()

    qs = (
        PhieuMuon.objects.select_related("doc_gia", "doc_gia__khoa", "nguoi_lap")
        .annotate(
            so_cuon=Count("chi_tiet_list"),
            chua_tra=Count("chi_tiet_list", filter=Q(chi_tiet_list__ngay_tra_thuc_te__isnull=True)),
        )
        .order_by("-ngay_muon", "-ma_phieu")
    )
    if status == "QuaHan":
        qs = qs.filter(
            Q(trang_thai="QuaHan")
            | Q(han_tra__lt=today, chi_tiet_list__ngay_tra_thuc_te__isnull=True)
        ).distinct()
    elif status in ("DangMuon", "DaTraMotPhan", "HoanTat"):
        qs = qs.filter(trang_thai=status)

    if q:
        q_filter = Q(doc_gia__ma_so_the__icontains=q) | Q(doc_gia__ho_ten__icontains=q)
        if q.lstrip("#").isdigit():
            q_filter |= Q(ma_phieu=int(q.lstrip("#")))
        qs = qs.filter(q_filter)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    summary = {
        "total": PhieuMuon.objects.count(),
        "active": PhieuMuon.objects.filter(
            chi_tiet_list__ngay_tra_thuc_te__isnull=True
        ).distinct().count(),
        "overdue": PhieuMuon.objects.filter(
            Q(trang_thai="QuaHan")
            | Q(han_tra__lt=today, chi_tiet_list__ngay_tra_thuc_te__isnull=True)
        ).distinct().count(),
        "completed": PhieuMuon.objects.filter(trang_thai="HoanTat").count(),
    }

    return render(
        request,
        "library/loan_list.html",
        {
            "page_obj": page_obj,
            "selected_status": status,
            "q": q,
            "today": today,
            "summary": summary,
        },
    )


@staff_required
def loan_create(request):
    if request.method == "POST":
        form = LoanCreateForm(request.POST)
        if form.is_valid():
            doc_gia = form.cleaned_data["doc_gia"]
            copies = list(form.cleaned_data["ban_sao_ids"].values_list("pk", flat=True))
            han_tra = form.cleaned_data["han_tra"]
            ghi_chu = form.cleaned_data["ghi_chu"]
            try:
                phieu = create_loan_transaction(
                    doc_gia_id=doc_gia.pk,
                    ban_sao_ids=copies,
                    han_tra=han_tra,
                    nguoi_lap=request.user,
                    ghi_chu=ghi_chu,
                )
                messages.success(request, f"Đã lập thành công Phiếu mượn #{phieu.ma_phieu}.")
                return redirect("loan_detail", pk=phieu.pk)
            except LibraryBusinessError as exc:
                messages.error(request, str(exc))
    else:
        initial = {}
        copy_param = _parse_int_id(request.GET.get("copy"))
        if copy_param:
            initial["ban_sao_ids"] = [copy_param]
        member_param = _parse_int_id(request.GET.get("member"))
        if member_param:
            initial["doc_gia"] = member_param
        form = LoanCreateForm(initial=initial)

    available_copies = list(form.fields["ban_sao_ids"].queryset)
    selected_ids = set()
    if form.is_bound:
        selected_ids = {str(x) for x in request.POST.getlist("ban_sao_ids")}
    elif form.initial.get("ban_sao_ids"):
        selected_ids = {str(x) for x in form.initial["ban_sao_ids"]}

    return render(
        request,
        "library/loan_create.html",
        {
            "form": form,
            "available_copies": available_copies,
            "selected_ids": selected_ids,
            "today_iso": timezone.localdate().isoformat(),
        },
    )


@staff_required
def loan_detail(request, pk: int):
    phieu = get_object_or_404(
        PhieuMuon.objects.select_related("doc_gia", "doc_gia__khoa", "nguoi_lap"), pk=pk
    )
    items = list(phieu.chi_tiet_list.select_related("ban_sao", "ban_sao__dau_sach").all())
    today = timezone.localdate()
    unreturned_count = sum(1 for item in items if item.ngay_tra_thuc_te is None)
    total_fine = sum((item.tien_phat for item in items), Decimal("0"))
    overdue_days = max((today - phieu.han_tra).days, 0) if unreturned_count > 0 else 0
    estimated_fine_per_book = LATE_FEE_PER_DAY * overdue_days

    return render(
        request,
        "library/loan_detail.html",
        {
            "phieu": phieu,
            "items": items,
            "today": today,
            "unreturned_count": unreturned_count,
            "total_fine": total_fine,
            "overdue_days": overdue_days,
            "estimated_fine_per_book": estimated_fine_per_book,
            "is_dynamically_overdue": overdue_days > 0,
        },
    )


@staff_required
@require_POST
def loan_return_item(request, pk: int, item_pk: int):
    tinh_trang = request.POST.get("tinh_trang_khi_tra", "Tot")
    mark_lost = request.POST.get("mark_lost") == "1"
    try:
        ct = return_book_item(
            chi_tiet_id=item_pk,
            tinh_trang_khi_tra=tinh_trang,
            mark_lost=mark_lost,
            phieu_muon_id=pk,
        )
        messages.success(
            request,
            f"Đã ghi nhận trả bản sao {ct.ban_sao.ma_vach}. Tiền phạt: {ct.tien_phat:,.0f} VNĐ.",
        )
    except LibraryBusinessError as exc:
        messages.error(request, str(exc))
    return redirect("loan_detail", pk=pk)


@staff_required
def catalog_manage(request):
    khoa_form = KhoaForm(prefix="khoa")
    tl_form = TheLoaiForm(prefix="tl")
    nxb_form = NhaXuatBanForm(prefix="nxb")

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_khoa":
            khoa_form = KhoaForm(request.POST, prefix="khoa")
            if khoa_form.is_valid():
                khoa_form.save()
                messages.success(request, "Đã thêm Khoa mới.")
                return redirect("catalog_manage")
        elif action == "add_tl":
            tl_form = TheLoaiForm(request.POST, prefix="tl")
            if tl_form.is_valid():
                tl_form.save()
                messages.success(request, "Đã thêm Thể loại mới.")
                return redirect("catalog_manage")
        elif action == "add_nxb":
            nxb_form = NhaXuatBanForm(request.POST, prefix="nxb")
            if nxb_form.is_valid():
                nxb_form.save()
                messages.success(request, "Đã thêm Nhà xuất bản mới.")
                return redirect("catalog_manage")
        elif action == "del_khoa":
            obj_id = _parse_int_id(request.POST.get("id"))
            if not obj_id:
                messages.error(request, "Mã Khoa không hợp lệ.")
                return redirect("catalog_manage")
            obj = get_object_or_404(Khoa, pk=obj_id)
            try:
                obj.delete()
                messages.success(request, f"Đã xóa Khoa '{obj.ten_khoa}'.")
            except ProtectedError:
                messages.error(request, "Không thể xóa Khoa đang có độc giả.")
            return redirect("catalog_manage")
        elif action == "del_tl":
            obj_id = _parse_int_id(request.POST.get("id"))
            if not obj_id:
                messages.error(request, "Mã Thể loại không hợp lệ.")
                return redirect("catalog_manage")
            obj = get_object_or_404(TheLoai, pk=obj_id)
            try:
                obj.delete()
                messages.success(request, f"Đã xóa Thể loại '{obj.ten_the_loai}'.")
            except ProtectedError:
                messages.error(request, "Không thể xóa Thể loại đang có đầu sách.")
            return redirect("catalog_manage")
        elif action == "del_nxb":
            obj_id = _parse_int_id(request.POST.get("id"))
            if not obj_id:
                messages.error(request, "Mã Nhà xuất bản không hợp lệ.")
                return redirect("catalog_manage")
            obj = get_object_or_404(NhaXuatBan, pk=obj_id)
            try:
                obj.delete()
                messages.success(request, f"Đã xóa Nhà xuất bản '{obj.ten_nxb}'.")
            except ProtectedError:
                messages.error(request, "Không thể xóa Nhà xuất bản đang có đầu sách.")
            return redirect("catalog_manage")

    return render(
        request,
        "library/catalog_manage.html",
        {
            "khoa_list": Khoa.objects.annotate(so_doc_gia=Count("doc_gia_list")),
            "tl_list": TheLoai.objects.annotate(so_dau_sach=Count("dau_sach_list")),
            "nxb_list": NhaXuatBan.objects.annotate(so_dau_sach=Count("dau_sach_list")),
            "khoa_form": khoa_form,
            "tl_form": tl_form,
            "nxb_form": nxb_form,
        },
    )


@staff_required
def reports(request):
    today = timezone.localdate()

    by_category = list(
        TheLoai.objects.annotate(
            so_dau_sach=Count("dau_sach_list", distinct=True),
            so_ban_sao=Count("dau_sach_list__ban_sao_list", distinct=True),
            luot_muon=Count("dau_sach_list__ban_sao_list__chi_tiet_list", distinct=True),
        ).order_by("-luot_muon", "ten_the_loai")
    )

    by_department = list(
        Khoa.objects.annotate(
            so_doc_gia=Count("doc_gia_list", distinct=True),
            so_phieu_muon=Count("doc_gia_list__phieu_muon_list", distinct=True),
            tong_phat=Coalesce(
                Sum("doc_gia_list__phieu_muon_list__chi_tiet_list__tien_phat"),
                Value(0, output_field=DecimalField(max_digits=12, decimal_places=2)),
            ),
        ).order_by("-so_phieu_muon", "ten_khoa")
    )

    top_books = list(
        DauSach.objects.select_related("the_loai")
        .annotate(luot_muon=Count("ban_sao_list__chi_tiet_list"))
        .filter(luot_muon__gt=0)
        .order_by("-luot_muon", "tieu_de")[:10]
    )

    overdue_items = list(
        ChiTietMuonTra.objects.select_related(
            "phieu_muon", "phieu_muon__doc_gia", "ban_sao", "ban_sao__dau_sach"
        )
        .filter(ngay_tra_thuc_te__isnull=True, phieu_muon__han_tra__lt=today)
        .order_by("phieu_muon__han_tra")
    )

    max_cat_loans = max((r.luot_muon for r in by_category), default=1) or 1
    max_dept_loans = max((r.so_phieu_muon for r in by_department), default=1) or 1
    total_fines_collected = sum((r.tong_phat for r in by_department), Decimal("0"))
    estimated_overdue_fines = sum(
        (LATE_FEE_PER_DAY * max((today - item.phieu_muon.han_tra).days, 0) for item in overdue_items),
        Decimal("0"),
    )

    report_kpis = {
        "total_loan_items": ChiTietMuonTra.objects.count(),
        "active_items": ChiTietMuonTra.objects.filter(ngay_tra_thuc_te__isnull=True).count(),
        "overdue_count": len(overdue_items),
        "total_fines_collected": total_fines_collected,
        "estimated_overdue_fines": estimated_overdue_fines,
    }

    return render(
        request,
        "library/reports.html",
        {
            "by_category": by_category,
            "by_department": by_department,
            "top_books": top_books,
            "overdue_items": overdue_items,
            "max_cat_loans": max_cat_loans,
            "max_dept_loans": max_dept_loans,
            "report_kpis": report_kpis,
            "today": today,
        },
    )


@login_required
def my_loans(request):
    doc_gia = getattr(request.user, "doc_gia", None)
    today = timezone.localdate()
    loans = []
    active_borrowed = 0
    overdue_count = 0
    total_fine = Decimal("0")

    if doc_gia:
        loans = list(
            PhieuMuon.objects.filter(doc_gia=doc_gia)
            .prefetch_related("chi_tiet_list__ban_sao__dau_sach")
            .order_by("-ngay_muon", "-ma_phieu")
        )
        for loan in loans:
            items = list(loan.chi_tiet_list.all())
            unreturned = sum(1 for ct in items if ct.ngay_tra_thuc_te is None)
            active_borrowed += unreturned
            loan.unreturned_count = unreturned
            loan.is_overdue = unreturned > 0 and loan.han_tra < today
            if loan.is_overdue:
                overdue_count += 1
            for ct in items:
                total_fine += ct.tien_phat

    return render(
        request,
        "library/my_loans.html",
        {
            "doc_gia": doc_gia,
            "loans": loans,
            "today": today,
            "active_borrowed": active_borrowed,
            "overdue_count": overdue_count,
            "total_fine": total_fine,
        },
    )


@staff_required
def chapter17_demo(request):
    calc_fields = [
        "block_size",
        "record_size",
        "num_records",
        "key_size",
        "block_ptr_size",
        "record_ptr_size",
    ]
    has_calc_params = any(k in request.GET for k in calc_fields)
    if has_calc_params:
        calc_form = IndexCalculatorForm(request.GET)
        if calc_form.is_valid():
            cd = calc_form.cleaned_data
        else:
            cd = {
                "block_size": 4096,
                "record_size": 150,
                "num_records": 300000,
                "key_size": 9,
                "block_ptr_size": 6,
                "record_ptr_size": 7,
            }
    else:
        cd = {
            "block_size": 4096,
            "record_size": 150,
            "num_records": 300000,
            "key_size": 9,
            "block_ptr_size": 6,
            "record_ptr_size": 7,
        }
        calc_form = IndexCalculatorForm(initial=cd)

    metrics = calculate_chapter17_metrics(**cd)
    author_prefix = request.GET.get("author_prefix", "Ramez").strip() or "Ramez"
    benchmark = run_chapter17_live_benchmark(author_prefix=author_prefix)

    # Tạo tỷ lệ thang logarit để trực quan hóa chênh lệch Block Accesses (10.000 vs 4)
    access_rows = [
        ("Tuyến tính (Không Index)", metrics["linear_avg_accesses"], "danger"),
        ("Nhị phân trên tệp thứ tự", metrics["binary_file_accesses"], "neutral"),
        ("Secondary Index đơn cấp", metrics["secondary_idx_accesses"], "neutral"),
        ("Primary Index đơn cấp", metrics["primary_idx_accesses"], "info"),
        ("B-Tree động (17.3.1)", metrics["btree_levels"] + 1, "amber"),
        ("B+-Tree InnoDB (17.3.2)", metrics["bplus_total_accesses"], "success"),
        ("Multilevel Index tĩnh", metrics["multilevel_accesses"], "success"),
    ]
    max_log = max((math.log10(max(val, 1) + 1) for _, val, _ in access_rows), default=1.0) or 1.0
    chart_bars = [
        {
            "label": label,
            "value": val,
            "tone": tone,
            "width_pct": max(6, round((math.log10(max(val, 1) + 1) / max_log) * 100)),
        }
        for label, val, tone in access_rows
    ]
    speedup_vs_linear = round(
        metrics["linear_avg_accesses"] / max(metrics["bplus_total_accesses"], 1), 1
    )
    max_bench_ms = max((r.elapsed_ms for r in benchmark["results"]), default=0.001) or 0.001
    benchmark_bars = [
        {
            "result": r,
            "width_pct": max(8, round((r.elapsed_ms / max_bench_ms) * 100)),
        }
        for r in benchmark["results"]
    ]

    return render(
        request,
        "library/chapter17_demo.html",
        {
            "calc_form": calc_form,
            "calc_params": cd,
            "metrics": metrics,
            "chart_bars": chart_bars,
            "speedup_vs_linear": speedup_vs_linear,
            "benchmark": benchmark,
            "benchmark_bars": benchmark_bars,
            "author_prefix": author_prefix,
        },
    )
