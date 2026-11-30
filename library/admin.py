from django.contrib import admin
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

admin.site.register(Khoa)
admin.site.register(DocGia)
admin.site.register(TheLoai)
admin.site.register(NhaXuatBan)
admin.site.register(DauSach)
admin.site.register(BanSaoSach)
admin.site.register(PhieuMuon)
admin.site.register(ChiTietMuonTra)
