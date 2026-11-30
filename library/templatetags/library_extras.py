from decimal import Decimal
from urllib.parse import urlencode
from django import template

register = template.Library()

LANGUAGE_LABELS = {
    "Tieng Viet": "Tiếng Việt",
    "Tieng Anh": "Tiếng Anh",
    "Tieng Phap": "Tiếng Pháp",
    "Tieng Nhat": "Tiếng Nhật",
}

CONDITION_LABELS = {
    "Moi": "Mới",
    "Tot": "Tốt",
    "Cu": "Cũ",
    "HuHong": "Hư hỏng",
}


@register.filter
def format_language(value):
    if not value:
        return "—"
    return LANGUAGE_LABELS.get(str(value).strip(), value)


@register.filter
def format_condition(value):
    if not value:
        return "—"
    return CONDITION_LABELS.get(str(value).strip(), value)


@register.filter
def vnd(value):
    if value is None or value == "":
        return "0 VNĐ"
    try:
        amount = int(round(Decimal(str(value))))
    except Exception:
        return f"{value} VNĐ"
    return f"{amount:,}".replace(",", ".") + " VNĐ"


@register.filter
def intdot(value):
    if value is None or value == "":
        return "0"
    try:
        num = int(round(Decimal(str(value))))
    except Exception:
        return str(value)
    return f"{num:,}".replace(",", ".")


@register.filter
def days_overdue(due_date, ref_date):
    if not due_date or not ref_date:
        return 0
    return max((ref_date - due_date).days, 0)


@register.filter
def mul(value, arg):
    try:
        return int(value) * int(arg)
    except Exception:
        return 0


@register.filter
def pct(part, total):
    try:
        if hasattr(total, "__len__"):
            t = float(len(total))
        else:
            t = float(total)
        if t <= 0:
            return 0
        return min(100, max(0, round((float(part) / t) * 100)))
    except Exception:
        return 0


@register.simple_tag(takes_context=True)
def query_string(context, **updates):
    """Giữ toàn bộ query params hiện tại và cập nhật tham số (vd: page=2) an toàn với URL-encoding."""
    params = context["request"].GET.copy()
    for key, value in updates.items():
        if value is None or value == "":
            params.pop(key, None)
        else:
            params[key] = str(value)
    return params.urlencode()


@register.simple_tag(takes_context=True)
def compact_page_range(context, page_obj, window=2):
    """Trả về danh sách số trang gọn có dấu '...' cho phân trang thân thiện."""
    current = page_obj.number
    total = page_obj.paginator.num_pages
    if total <= 7:
        return list(range(1, total + 1))

    pages = [1]
    start = max(2, current - window)
    end = min(total - 1, current + window)

    if start > 2:
        pages.append("...")
    pages.extend(range(start, end + 1))
    if end < total - 1:
        pages.append("...")
    pages.append(total)
    return pages
