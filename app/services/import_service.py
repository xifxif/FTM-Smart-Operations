import re

import pandas as pd

from app import db
from app.models.connection import Connection

# Semua sheet area pada file Excel yang berisi data koneksi.
# Sheet lain (DASHBOARD, Pivot Table, REF_*, dsb) adalah data
# pendukung/ringkasan, bukan data koneksi mentah, jadi tidak dibaca.
#
# Key = nama sheet asli di Excel, value = label area yang disimpan
# ke kolom Connection.area (dipakai untuk filter TSM/SPA/GRU/CMS
# di halaman OA/EA/ODC/GPON, biar rack dari tiap area tidak
# tercampur jadi satu daftar panjang).
DATA_SHEETS = {
    "SPA": "SPA",
    "TSM New": "TSM",
    "RJP": "RJP",
    "CMS": "CMS",
    "GRU": "GRU",
    "BNJ": "BNJ",
}


def clean(value):
    """Mengubah NaN menjadi None, dan merapikan spasi di awal/akhir teks.

    Data sumber sering punya spasi liar (mis. " PANEL-1", "FTM-TSM-EA-03 ")
    yang membuat filter exact-match di halaman EA/OA/ODC gagal mencocokkan
    port meski datanya sebenarnya ada.
    """
    if pd.isna(value):
        return None

    if isinstance(value, str):
        value = value.strip()

        if value == "":
            return None

    return value


def to_int(value):
    """Konversi ke integer, jika gagal maka None"""
    value = clean(value)

    if value is None:
        return None

    try:
        return int(float(value))
    except:
        return None


def normalize_panel(value):
    """Rapikan format nama panel jadi persis 'PANEL-<angka>'.
    """
    value = clean(value)

    if value is None:
        return None

    text = str(value).strip()

    match = re.match(r"^PANEL-?\s*(\d+)", text, re.IGNORECASE)
    if match:
        return f"PANEL-{int(match.group(1))}"

    try:
        return f"PANEL-{int(float(text))}"
    except (TypeError, ValueError):
        return text


def import_excel(filepath):

    # Hapus data lama
    Connection.query.delete()
    db.session.commit()

    total = 0
    skip = 0

    for sheet_name, area_label in DATA_SHEETS.items():

        try:
            df = pd.read_excel(filepath, sheet_name=sheet_name)
        except ValueError:
            # Sheet tidak ditemukan di file ini, lewati.
            print(f"SHEET '{sheet_name}' tidak ditemukan, dilewati.")
            continue

        for index, row in df.iterrows():

            # Lewati baris yang benar-benar kosong di semua kolom.
            # Baris yang cuma sebagian terisi (mis. hanya OA_RACK/OA_PANEL
            # tanpa OLT) tetap diimpor apa adanya, sesuai data sumber.
            if row.isna().all():
                continue

            feeder_name = clean(row["FEEDER_NAME"])
            oa_slot = clean(row["OA_SLOT"])
            oa_port = clean(row["OA_PORT"])

            # ===============================
            # Kasus khusus:
            # OA_SLOT berisi FE-TSM-xx
            # ===============================
            if isinstance(oa_slot, str) and oa_slot.startswith("FE-"):

                feeder_name = oa_slot
                oa_slot = None
                oa_port = None

            try:

                data = Connection(

                    area=area_label,

                    sto=clean(row["STO"]),

                    olt=clean(row["OLT"]),
                    olt_slot=to_int(row["OLT/SLOT"]),
                    olt_port=to_int(row["OLT/PORT"]),

                    ea_rack=clean(row["EA_RACK"]),
                    ea_panel=normalize_panel(row["EA_PANEL"]),
                    ea_slot=to_int(row["EA_SLOT"]),
                    ea_port=to_int(row["EA_PORT"]),

                    oa_rack=clean(row["OA_RACK"]),
                    oa_panel=normalize_panel(row["OA_PANEL"]),
                    oa_slot=to_int(oa_slot),
                    oa_port=to_int(oa_port),

                    feeder_name=feeder_name,
                    feeder_kap=to_int(row["FEEDER_KAP"]),
                    feeder_core=to_int(row["FEEDER_CORE"]),

                    feeder_otdr_jarak=clean(row["FEEDER_OTDR_JARAK"]),
                    feeder_otdr_redaman=clean(row["FEEDER_OTDR_REDAMAN"]),

                    feeder_core_status=clean(row["FEEDER_CORE_STATUS"]),

                    feeder_name_odc=clean(row["FEEDER_NAME_ODC"]),

                    odc_name=clean(row["ODC_NAME"]),
                    odc_panel=normalize_panel(row["ODC_PANEL"]),
                    odc_port=to_int(row["ODC_PORT"]),

                    odc_feeder_core=to_int(row["ODC_FEEDER_CORE"]),

                    keterangan=clean(row["KETERANGAN"])

                )

                db.session.add(data)
                total += 1

            except Exception as e:

                skip += 1

                print("=" * 80)
                print(f"SHEET '{sheet_name}' BARIS {index + 2} DI-SKIP")
                print(e)
                print(row)
                print("=" * 80)

        print(f"Sheet '{sheet_name}' selesai diproses ({len(df)} baris).")

    db.session.commit()

    print(f"IMPORT SELESAI")
    print(f"BERHASIL : {total}")
    print(f"DI-SKIP  : {skip}")

    return total