"""
Sumber data wilayah/STO/area yang dipakai bersama oleh halaman
GPON, EA, OA, dan ODC.

STATIC_REGIONS & STATIC_AREA_OPTIONS adalah data bawaan sistem (tidak
berubah). Fungsi get_regions()/get_area_options() di bawah menggabungkan
data statis itu dengan STO baru yang ditambahkan admin lewat menu
Data > Tambah STO (tabel `stos`), supaya STO baru otomatis muncul di
semua dropdown STO/Area tanpa perlu mengubah data bawaan.
"""

STATIC_REGIONS = {
    "Tasikmalaya": ["TSM"],
    "Singaparna": ["SPA", "RJP", "CIW", "CBL"],
    "Garut": ["GRU", "CBT", "CKJ", "KDN", "LAG", "MLB", "PMP", "WNR"],
    "Ciamis": ["CMS", "MNJ"],
    "Banjar": ["BNJ", "BJS", "PAX"],
}

STATIC_AREA_OPTIONS = ["TSM", "SPA", "GRU", "CMS", "BNJ"]


def _extra_stos():
    """Ambil semua STO tambahan dari database. Dibungkus try/except
    supaya halaman lain tetap jalan normal walau tabel `stos` belum
    ada (misal migrasi belum dijalankan)."""

    from app.models.sto import Sto

    try:
        return Sto.query.order_by(Sto.id).all()
    except Exception:
        return []


def get_regions():
    """Dict {nama_wilayah: [daftar kode STO]}, gabungan data statis +
    STO baru dari database."""

    regions = {region: list(stos) for region, stos in STATIC_REGIONS.items()}

    for item in _extra_stos():
        bucket = regions.setdefault(item.wilayah, [])
        if item.kode not in bucket:
            bucket.append(item.kode)

    return regions


def get_area_options():
    """List kode area (dipakai dropdown Area di EA/OA/ODC), gabungan
    data statis + kode area baru yang dibawa oleh STO yang membentuk
    wilayah baru."""

    options = list(STATIC_AREA_OPTIONS)

    for item in _extra_stos():
        if item.area and item.area not in options:
            options.append(item.area)

    return options


def get_all_sto_codes():
    """Semua kode STO yang dikenal sistem (statis + tambahan), dipakai
    untuk validasi supaya STO baru tidak dobel dengan yang sudah ada."""

    codes = set()

    for stos in STATIC_REGIONS.values():
        codes.update(stos)

    for item in _extra_stos():
        codes.add(item.kode)

    return codes


def area_for_sto(sto):
    """Cari kode area (dipakai filter EA/OA/ODC) berdasarkan STO GPON.

    Kalau STO-nya sudah salah satu kode area utama, dipakai langsung.
    Kalau STO-nya adalah sub-STO, dipetakan ke kode area wilayahnya."""

    if not sto:
        return "TSM"

    options = get_area_options()

    if sto in options:
        return sto

    for stos in get_regions().values():
        if sto in stos:
            return stos[0]

    return "TSM"
