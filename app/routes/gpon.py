from flask import Blueprint, render_template, request, redirect, url_for

from app.models.connection import Connection
from app.utils.status import status_slug
from app.utils.network_data import get_regions
from app.utils.access import view_only_mode

gpon_bp = Blueprint("gpon", __name__)

# NOTE: daftar wilayah/STO "bawaan sistem" ada di
# app/utils/network_data.py (STATIC_REGIONS). REGIONS di sini dipakai
# hanya untuk kompatibilitas modul lain yang masih mengimpornya
# (nilainya statis, TIDAK ikut STO baru dari menu Tambah STO — pakai
# get_regions() untuk itu).
from app.utils.network_data import STATIC_REGIONS as REGIONS

GPON_SLOTS = [1, 2, 3, 4, 5, 6, 7, 8, 11, 12, 13, 15, 16, 17, 18]


@gpon_bp.route("/gpon/<sto>/<path:olt>")
def gpon_page(sto, olt):

    mode = view_only_mode(request.args.get("mode", "view"))

    # Wilayah & daftar STO (gabungan bawaan sistem + STO baru dari
    # menu Data > Tambah STO)
    regions = get_regions()

    selected_region = request.args.get("region")

    if not selected_region:
        for region, stos in regions.items():
            if sto in stos:
                selected_region = region
                break

    sto_list = regions.get(selected_region, [])

    # ===========================
    # Daftar OLT GPON pada STO ini
    # ===========================

    olts = (
        Connection.query
        .with_entities(Connection.olt)
        .filter(
            Connection.sto == sto,
            Connection.olt.like("GPON%")
        )
        .distinct()
        .order_by(Connection.olt)
        .all()
    )

    olt_list = [o[0] for o in olts]

    # Belum ada OLT GPON sama sekali untuk STO ini.
    if not olt_list:
        return render_template(
            "network/gpon.html",
            sto=sto,
            olt=olt,
            regions=regions,
            selected_region=selected_region,
            sto_list=sto_list,
            olt_list=[],
            gpon_slots=GPON_SLOTS,
            used_ports={},
            mode=mode,
        )

    # OLT yang diminta bukan bagian dari STO ini -> pindah ke OLT pertama.
    if olt not in olt_list:
        return redirect(
            url_for(
                "gpon.gpon_page",
                sto=sto,
                olt=olt_list[0],
                region=selected_region,
                mode=mode,
            )
        )

    # ===========================
    # Ambil SELURUH data OLT ini (bukan per slot)
    # ===========================

    data = (
        Connection.query
        .filter_by(olt=olt)
        .all()
    )

    used_ports = {}

    for item in data:

        if item.olt_slot is not None and item.olt_port is not None:

            used_ports[(int(item.olt_slot), int(item.olt_port))] = {
                "id": item.id,
                "status": status_slug(item.feeder_core_status),
                "label": item.feeder_core_status or "Belum ada data",
            }

    # ===========================
    # Kirim ke HTML
    # ===========================

    return render_template(
        "network/gpon.html",
        sto=sto,
        olt=olt,
        regions=regions,
        selected_region=selected_region,
        sto_list=sto_list,
        olt_list=olt_list,
        gpon_slots=GPON_SLOTS,
        used_ports=used_ports,
        mode=mode,
    )
