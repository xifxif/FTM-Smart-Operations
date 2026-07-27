from datetime import datetime
from app import db


class Sto(db.Model):
    """STO tambahan yang dibuat lewat menu Data > Tambah STO.

    Daftar STO "bawaan sistem" (TSM, SPA, GRU, dst) tetap didefinisikan
    statis di app/utils/network_data.py supaya data lama tidak berubah.
    Baris di tabel ini isinya STO BARU yang ditambahkan admin lewat
    aplikasi, lalu digabung (merge) dengan daftar statis tsb setiap kali
    dropdown STO/Area di GPON, EA, OA, dan ODC ditampilkan.
    """

    __tablename__ = "stos"

    id = db.Column(db.Integer, primary_key=True)

    # Kode STO, contoh: "CKR"
    kode = db.Column(db.String(10), unique=True, nullable=False)

    # Nama wilayah/region tempat STO ini berada, contoh: "Tasikmalaya".
    # Kalau dipilih wilayah yang sudah ada, STO ini akan nempel ke
    # wilayah tsb. Kalau wilayah baru, STO ini otomatis jadi kode area
    # utama untuk wilayah barunya.
    wilayah = db.Column(db.String(50), nullable=False)

    # Kode area (dipakai untuk filter dropdown Area di EA/OA/ODC).
    area = db.Column(db.String(10), nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
