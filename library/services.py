from dataclasses import dataclass
from datetime import date
from decimal import Decimal
import math
import time
from django.db import connection, transaction
from django.utils import timezone
from .models import BanSaoSach, ChiTietMuonTra, DocGia, PhieuMuon

MAX_ACTIVE_LOANS_PER_MEMBER = 5
LATE_FEE_PER_DAY = Decimal("5000.00")


class LibraryBusinessError(Exception):
    """Lỗi nghiệp vụ hợp lệ cần hiển thị rõ cho thủ thư và rollback giao dịch."""


def create_loan_transaction(*, doc_gia_id: int, ban_sao_ids: list[int], han_tra: date, nguoi_lap=None, ghi_chu: str = "") -> PhieuMuon:
    """
    Nghiệp vụ lập phiếu mượn nguyên tử (ACID Transaction):
    1. Kiểm tra độc giả tồn tại và thẻ đang ở trạng thái HoatDong.
    2. Kiểm tra hạn trả >= ngày mượn.
    3. Kiểm tra tổng số sách chưa trả (hiện tại + mượn mới) <= MAX_ACTIVE_LOANS_PER_MEMBER.
    4. Khóa bản sao (select_for_update khi DBMS hỗ trợ), xác nhận mọi bản sao đều CoSan.
    5. Tạo PhieuMuon, ChiTietMuonTra và cập nhật BanSaoSach.trang_thai = 'DangMuon'.
    """
    if not ban_sao_ids:
        raise LibraryBusinessError("Vui lòng chọn ít nhất một bản sao sách để lập phiếu mượn.")

    unique_copy_ids = list(dict.fromkeys(ban_sao_ids))
    today = timezone.localdate()

    if han_tra < today:
        raise LibraryBusinessError("Hạn trả phải lớn hơn hoặc bằng ngày mượn hôm nay.")

    with transaction.atomic():
        doc_gia = DocGia.objects.select_for_update().filter(pk=doc_gia_id).first()
        if not doc_gia:
            raise LibraryBusinessError("Không tìm thấy độc giả được chọn.")
        if doc_gia.trang_thai != "HoatDong":
            raise LibraryBusinessError(
                f"Thẻ của độc giả {doc_gia.ho_ten} ({doc_gia.ma_so_the}) đang bị khóa, không thể mượn sách."
            )

        active_count = ChiTietMuonTra.objects.filter(
            phieu_muon__doc_gia=doc_gia,
            ngay_tra_thuc_te__isnull=True,
        ).count()

        if active_count + len(unique_copy_ids) > MAX_ACTIVE_LOANS_PER_MEMBER:
            raise LibraryBusinessError(
                f"Độc giả đang giữ {active_count} cuốn, không thể mượn thêm {len(unique_copy_ids)} cuốn "
                f"(giới hạn tối đa {MAX_ACTIVE_LOANS_PER_MEMBER} cuốn cùng lúc)."
            )

        copies = list(
            BanSaoSach.objects.select_for_update()
            .select_related("dau_sach")
            .filter(pk__in=unique_copy_ids)
        )
        if len(copies) != len(unique_copy_ids):
            raise LibraryBusinessError("Có bản sao sách không tồn tại trong hệ thống.")

        for copy_obj in copies:
            if copy_obj.trang_thai != "CoSan":
                raise LibraryBusinessError(
                    f"Bản sao {copy_obj.ma_vach} ({copy_obj.dau_sach.tieu_de}) hiện không ở trạng thái Có sẵn."
                )
            if copy_obj.tinh_trang == "HuHong":
                raise LibraryBusinessError(
                    f"Bản sao {copy_obj.ma_vach} đang hư hỏng, cần bảo trì trước khi cho mượn."
                )

        phieu = PhieuMuon.objects.create(
            doc_gia=doc_gia,
            nguoi_lap=nguoi_lap if (nguoi_lap and nguoi_lap.is_authenticated) else None,
            ngay_muon=today,
            han_tra=han_tra,
            trang_thai="DangMuon",
            ghi_chu=ghi_chu or "",
        )

        for copy_obj in copies:
            ChiTietMuonTra.objects.create(
                phieu_muon=phieu,
                ban_sao=copy_obj,
                tien_phat=Decimal("0.00"),
            )
            copy_obj.trang_thai = "DangMuon"
            copy_obj.save(update_fields=["trang_thai"])

        return phieu


def return_book_item(
    *,
    chi_tiet_id: int,
    tinh_trang_khi_tra: str = "Tot",
    mark_lost: bool = False,
    return_date: date | None = None,
    phieu_muon_id: int | None = None,
) -> ChiTietMuonTra:
    """
    Nghiệp vụ trả sách nguyên tử:
    - Tính tiền phạt tự động nếu trả trễ hạn (5.000 VNĐ/ngày).
    - Cập nhật trạng thái bản sao về CoSan (hoặc Mat nếu mất).
    - Đồng bộ trạng thái PhieuMuon (DaTraMotPhan hoặc HoanTat).
    """
    actual_return = return_date or timezone.localdate()

    with transaction.atomic():
        qs = ChiTietMuonTra.objects.select_for_update().select_related("phieu_muon", "ban_sao")
        if phieu_muon_id is not None:
            qs = qs.filter(pk=chi_tiet_id, phieu_muon_id=phieu_muon_id)
        else:
            qs = qs.filter(pk=chi_tiet_id)
        ct = qs.first()
        if not ct:
            raise LibraryBusinessError("Không tìm thấy chi tiết mượn trả thuộc phiếu mượn này.")
        if ct.ngay_tra_thuc_te is not None:
            raise LibraryBusinessError("Bản sao này đã được ghi nhận trả trước đó.")

        phieu = ct.phieu_muon
        late_days = max((actual_return - phieu.han_tra).days, 0)
        fine = LATE_FEE_PER_DAY * late_days

        ct.ngay_tra_thuc_te = actual_return
        ct.tien_phat = fine
        ct.tinh_trang_khi_tra = "Mất sách" if mark_lost else tinh_trang_khi_tra
        ct.save(update_fields=["ngay_tra_thuc_te", "tien_phat", "tinh_trang_khi_tra"])

        copy_obj = ct.ban_sao
        copy_obj.trang_thai = "Mat" if mark_lost else "CoSan"
        if not mark_lost and tinh_trang_khi_tra in ("Moi", "Tot", "Cu", "HuHong"):
            copy_obj.tinh_trang = tinh_trang_khi_tra
        copy_obj.save(update_fields=["trang_thai", "tinh_trang"])

        remaining = phieu.chi_tiet_list.filter(ngay_tra_thuc_te__isnull=True).count()
        if remaining == 0:
            phieu.trang_thai = "HoanTat"
        else:
            phieu.trang_thai = "QuaHan" if actual_return > phieu.han_tra else "DaTraMotPhan"
        phieu.save(update_fields=["trang_thai"])

        return ct


def calculate_chapter17_metrics(
    *,
    block_size: int,
    record_size: int,
    num_records: int,
    key_size: int,
    block_ptr_size: int,
    record_ptr_size: int,
) -> dict:
    """
    Tính toán thông số truy cập đĩa theo Chương 17 (Elmasri & Navathe, 7th Ed., Sections 17.1 - 17.3).
    """
    bfr = max(block_size // record_size, 1)
    b_data = math.ceil(num_records / bfr)
    linear_avg_accesses = math.ceil(b_data / 2)
    binary_file_accesses = math.ceil(math.log2(max(b_data, 1))) if b_data > 1 else 1

    # Single-level Primary Index (17.1.1): 1 entry per data block (nondense)
    entry_size = key_size + block_ptr_size
    bfr_i = max(block_size // entry_size, 2)
    b_primary_idx = math.ceil(b_data / bfr_i)
    primary_idx_accesses = (math.ceil(math.log2(b_primary_idx)) if b_primary_idx > 1 else 0) + 1

    # Single-level Secondary Index on Key (17.1.3): 1 entry per record (dense)
    b_secondary_idx = math.ceil(num_records / bfr_i)
    secondary_idx_accesses = (math.ceil(math.log2(b_secondary_idx)) if b_secondary_idx > 1 else 0) + 1

    # Multilevel Index (17.2): fan-out fo = bfr_i
    fo = bfr_i
    ml_levels = 1
    entries = b_data
    while math.ceil(entries / fo) > 1:
        entries = math.ceil(entries / fo)
        ml_levels += 1
    multilevel_accesses = ml_levels + 1

    # B-Tree order p (17.3.1): (p * P) + ((p - 1) * (V + Pr)) <= B
    p_btree = max((block_size + key_size + record_ptr_size) // (block_ptr_size + key_size + record_ptr_size), 3)
    avg_btree_fanout = max(math.floor(0.69 * p_btree), 2)
    btree_levels = max(math.ceil(math.log(max(num_records, 2), avg_btree_fanout)), 1)

    # B+-Tree internal order p and leaf order p_leaf (17.3.2):
    # Internal: (p * P) + ((p - 1) * V) <= B
    p_bplus_internal = max((block_size + key_size) // (block_ptr_size + key_size), 3)
    # Leaf: (p_leaf * (Pr + V)) + P <= B
    p_bplus_leaf = max((block_size - block_ptr_size) // (record_ptr_size + key_size), 2)

    avg_internal_fanout = max(math.floor(0.69 * p_bplus_internal), 2)
    avg_leaf_entries = max(math.floor(0.69 * p_bplus_leaf), 1)
    leaf_blocks_needed = math.ceil(num_records / avg_leaf_entries)
    bplus_internal_levels = 1 if leaf_blocks_needed <= 1 else math.ceil(math.log(leaf_blocks_needed, avg_internal_fanout))
    bplus_total_accesses = bplus_internal_levels + 2  # root..internal + leaf + data block

    return {
        "bfr": bfr,
        "b_data": b_data,
        "linear_avg_accesses": linear_avg_accesses,
        "binary_file_accesses": binary_file_accesses,
        "bfr_i": bfr_i,
        "b_primary_idx": b_primary_idx,
        "primary_idx_accesses": primary_idx_accesses,
        "b_secondary_idx": b_secondary_idx,
        "secondary_idx_accesses": secondary_idx_accesses,
        "multilevel_levels": ml_levels,
        "multilevel_accesses": multilevel_accesses,
        "p_btree": p_btree,
        "btree_levels": btree_levels,
        "p_bplus_internal": p_bplus_internal,
        "p_bplus_leaf": p_bplus_leaf,
        "bplus_total_accesses": bplus_total_accesses,
    }


@dataclass
class QueryBenchmarkResult:
    title: str
    section_ref: str
    sql_preview: str
    params_preview: str
    elapsed_ms: float
    row_count: int
    explain_rows: list[dict]
    uses_index: bool
    access_label: str


def _detect_explain_uses_index(vendor: str, explain_rows: list[dict]) -> tuple[bool, str]:
    if vendor == "mysql":
        for row in explain_rows:
            scan_type = str(row.get("type") or "").upper()
            key_used = row.get("key")
            if key_used and scan_type not in ("ALL", ""):
                return True, f"INDEX SCAN ({key_used})"
        return False, "FULL TABLE SCAN (ALL)"
    # SQLite EXPLAIN QUERY PLAN
    for row in explain_rows:
        detail = str(row.get("detail") or "")
        if "USING INDEX" in detail.upper() or "USING COVERING INDEX" in detail.upper():
            return True, "INDEX SEARCH"
    return False, "FULL TABLE SCAN"


def run_chapter17_live_benchmark(author_prefix: str = "Tác giả 005", category_id: int | None = None) -> dict:
    """
    Thực thi truy vấn thật trên CSDL hiện hành (MySQL 8.0 hoặc SQLite fallback)
    kèm kế hoạch thực thi EXPLAIN / EXPLAIN QUERY PLAN và thời gian thực thi (ms).
    """
    vendor = connection.vendor  # 'mysql' or 'sqlite'
    like_pattern = f"{author_prefix}%"

    if category_id is None:
        with connection.cursor() as cur:
            cur.execute("SELECT ma_the_loai FROM the_loai ORDER BY ma_the_loai LIMIT 1")
            row = cur.fetchone()
            category_id = row[0] if row else 1

    if vendor == "mysql":
        queries = [
            (
                "1. Truy vấn B+-Tree Secondary Index (Prefix LIKE)",
                "Mục 17.1.3 & 17.3.2 — Index Range Scan",
                "SELECT ma_dau_sach, isbn, tieu_de, tac_gia FROM dau_sach WHERE tac_gia LIKE %s",
                [like_pattern],
            ),
            (
                "2. Bẫy vô hiệu hóa Index bằng hàm (Full Table Scan)",
                "Mục 17.5.3 & 17.6.3 — Function trên cột làm mất tác dụng Index",
                "SELECT ma_dau_sach, isbn, tieu_de, tac_gia FROM dau_sach WHERE SUBSTRING(tac_gia, 1, CHAR_LENGTH(%s)) = %s",
                [author_prefix, author_prefix],
            ),
            (
                "3. Composite Index (ma_the_loai, nam_xuat_ban)",
                "Mục 17.4.1 — Ordered Index on Multiple Attributes",
                "SELECT ma_dau_sach, tieu_de, nam_xuat_ban FROM dau_sach WHERE ma_the_loai = %s AND nam_xuat_ban >= 2020",
                [category_id],
            ),
        ]
    else:
        queries = [
            (
                "1. Truy vấn Secondary B-Tree Index (tìm chính xác / khoảng)",
                "Mục 17.1.3 & 17.3.2 — SEARCH USING INDEX",
                "SELECT ma_dau_sach, isbn, tieu_de, tac_gia FROM dau_sach WHERE tac_gia >= %s AND tac_gia < %s",
                [author_prefix, author_prefix + "\uffff"],
            ),
            (
                "2. Bẫy vô hiệu hóa Index bằng hàm (Full Table Scan)",
                "Mục 17.5.3 & 17.6.3 — SCAN toàn bảng khi bọc cột trong hàm",
                "SELECT ma_dau_sach, isbn, tieu_de, tac_gia FROM dau_sach WHERE SUBSTR(tac_gia, 1, LENGTH(%s)) = %s",
                [author_prefix, author_prefix],
            ),
            (
                "3. Composite Index (ma_the_loai, nam_xuat_ban)",
                "Mục 17.4.1 — Ordered Index on Multiple Attributes",
                "SELECT ma_dau_sach, tieu_de, nam_xuat_ban FROM dau_sach WHERE ma_the_loai = %s AND nam_xuat_ban >= 2020",
                [category_id],
            ),
        ]

    results: list[QueryBenchmarkResult] = []
    with connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM dau_sach")
        total_books = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM ban_sao_sach")
        total_copies = cur.fetchone()[0]

        for title, section_ref, sql, params in queries:
            start = time.perf_counter()
            cur.execute(sql, params)
            rows = cur.fetchall()
            elapsed_ms = round((time.perf_counter() - start) * 1000, 3)

            explain_prefix = "EXPLAIN " if vendor == "mysql" else "EXPLAIN QUERY PLAN "
            cur.execute(explain_prefix + sql, params)
            cols = [c[0] for c in cur.description]
            explain_rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            uses_index, access_label = _detect_explain_uses_index(vendor, explain_rows)
            params_preview = ", ".join(repr(p) for p in params)

            results.append(
                QueryBenchmarkResult(
                    title=title,
                    section_ref=section_ref,
                    sql_preview=sql,
                    params_preview=params_preview,
                    elapsed_ms=elapsed_ms,
                    row_count=len(rows),
                    explain_rows=explain_rows,
                    uses_index=uses_index,
                    access_label=access_label,
                )
            )

    return {
        "vendor": vendor,
        "total_books": total_books,
        "total_copies": total_copies,
        "results": results,
    }
