from datetime import datetime
from app import db


class Connection(db.Model):
    __tablename__ = "connections"

    id = db.Column(db.Integer, primary_key=True)

    # STO
    sto = db.Column(db.String(10))

    # Asal sheet Excel (TSM, SPA, GRU, CMS, RJP, BNJ).
    # Dipakai untuk filter di halaman OA/EA/ODC/GPON supaya rack dari
    # tiap area tidak tercampur jadi satu daftar panjang.
    area = db.Column(db.String(20))

    # OLT / GPON
    olt = db.Column(db.String(100))
    olt_slot = db.Column(db.Integer)
    olt_port = db.Column(db.Integer)

    # EA
    ea_rack = db.Column(db.String(100))
    ea_panel = db.Column(db.String(50))
    ea_slot = db.Column(db.Integer)
    ea_port = db.Column(db.Integer)

    # OA
    oa_rack = db.Column(db.String(100))
    oa_panel = db.Column(db.String(50))
    oa_slot = db.Column(db.Integer)
    oa_port = db.Column(db.Integer)

    # FEEDER
    feeder_name = db.Column(db.String(100))
    feeder_kap = db.Column(db.Integer)
    feeder_core = db.Column(db.Integer)

    feeder_otdr_jarak = db.Column(db.Float)
    feeder_otdr_redaman = db.Column(db.Float)

    feeder_core_status = db.Column(db.String(50))

    feeder_name_odc = db.Column(db.String(100))

    # ODC
    odc_name = db.Column(db.String(100))
    odc_panel = db.Column(db.String(50))
    odc_port = db.Column(db.Integer)

    odc_feeder_core = db.Column(db.Integer)

    # Keterangan
    keterangan = db.Column(db.Text)

    # Timestamp
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )