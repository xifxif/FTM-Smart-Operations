"""
Helper untuk mengubah nilai feeder_core_status jadi slug CSS
yang dipakai di halaman panel OA/EA/ODC/GPON (kotak port berwarna)
maupun di badge status pada halaman detail koneksi.

Isi Terpakai -> hijau
Kosong Baik  -> kuning
Kosong Rusak -> merah
(lainnya / kosong / tidak dikenali) -> abu-abu, netral
"""

STATUS_CLASS_MAP = {
    "Isi Terpakai": "isi-terpakai",
    "Kosong Baik": "kosong-baik",
    "Kosong Rusak": "kosong-rusak",
}


def status_slug(feeder_core_status):
    """Kembalikan slug CSS ('isi-terpakai' / 'kosong-baik' /
    'kosong-rusak' / 'kosong') dari nilai feeder_core_status.
    Nilai yang kosong atau tidak dikenali dianggap 'kosong'
    (abu-abu, netral)."""

    return STATUS_CLASS_MAP.get(feeder_core_status, "kosong")
