from flask import Blueprint, render_template, request, redirect, url_for, flash

from app import db
from app.models.sto import Sto
from app.utils.network_data import (
    get_regions,
    get_all_sto_codes,
    STATIC_REGIONS,
)
from app.utils.access import permission_required, CAN_MANAGE_ALL

sto_bp = Blueprint("sto", __name__)


@sto_bp.route("/data/sto", methods=["GET", "POST"])
@permission_required(*CAN_MANAGE_ALL)
def sto_list():

    regions = get_regions()

    if request.method == "POST":

        kode = (request.form.get("kode") or "").strip().upper()

        wilayah_pilihan = (request.form.get("wilayah") or "").strip()
        wilayah_baru = (request.form.get("wilayah_baru") or "").strip()

        wilayah = wilayah_baru if wilayah_pilihan == "__baru__" else wilayah_pilihan

        if not kode:
            flash("Kode STO wajib diisi.", "danger")
            return redirect(url_for("sto.sto_list"))

        if not wilayah:
            flash("Wilayah STO wajib dipilih/diisi.", "danger")
            return redirect(url_for("sto.sto_list"))

        if kode in get_all_sto_codes():
            flash(f"Kode STO '{kode}' sudah dipakai.", "danger")
            return redirect(url_for("sto.sto_list"))

        if wilayah in regions:
            # Wilayah sudah ada -> ikut kode area utama wilayah tsb.
            area = regions[wilayah][0]
        else:
            # Wilayah baru -> STO ini otomatis jadi kode area utamanya.
            area = kode

        new_sto = Sto(kode=kode, wilayah=wilayah, area=area)

        db.session.add(new_sto)
        db.session.commit()

        flash(f"STO '{kode}' berhasil ditambahkan ke wilayah {wilayah}.", "success")

        return redirect(url_for("sto.sto_list"))

    extra_stos = Sto.query.order_by(Sto.wilayah, Sto.kode).all()

    return render_template(
        "admin/sto_list.html",
        regions=regions,
        static_regions=STATIC_REGIONS,
        extra_stos=extra_stos,
    )


@sto_bp.route("/data/sto/<int:sto_id>/edit", methods=["POST"])
@permission_required(*CAN_MANAGE_ALL)
def sto_edit(sto_id):

    sto = Sto.query.get_or_404(sto_id)
    regions = get_regions()

    kode = (request.form.get("kode") or "").strip().upper()

    wilayah_pilihan = (request.form.get("wilayah") or "").strip()
    wilayah_baru = (request.form.get("wilayah_baru") or "").strip()

    wilayah = wilayah_baru if wilayah_pilihan == "__baru__" else wilayah_pilihan

    if not kode:
        flash("Kode STO wajib diisi.", "danger")
        return redirect(url_for("sto.sto_list"))

    if not wilayah:
        flash("Wilayah STO wajib dipilih/diisi.", "danger")
        return redirect(url_for("sto.sto_list"))

    # Kode STO wajib unik, kecuali kalau memang kode milik baris ini sendiri.
    existing_codes = get_all_sto_codes()
    existing_codes.discard(sto.kode)

    if kode in existing_codes:
        flash(f"Kode STO '{kode}' sudah dipakai.", "danger")
        return redirect(url_for("sto.sto_list"))

    if wilayah in regions and wilayah != sto.wilayah:
        # Pindah ke wilayah yang sudah ada -> ikut kode area utama wilayah tsb.
        area = regions[wilayah][0]
    elif wilayah == sto.wilayah:
        # Wilayah tidak berubah -> pertahankan kode area yang sudah ada.
        area = sto.area
    else:
        # Wilayah baru -> STO ini otomatis jadi kode area utamanya.
        area = kode

    sto.kode = kode
    sto.wilayah = wilayah
    sto.area = area

    db.session.commit()

    flash(f"STO '{kode}' berhasil diperbarui.", "success")

    return redirect(url_for("sto.sto_list"))


@sto_bp.route("/data/sto/<int:sto_id>/delete", methods=["POST"])
@permission_required(*CAN_MANAGE_ALL)
def sto_delete(sto_id):

    sto = Sto.query.get_or_404(sto_id)

    kode = sto.kode

    db.session.delete(sto)
    db.session.commit()

    flash(f"STO '{kode}' berhasil dihapus.", "success")

    return redirect(url_for("sto.sto_list"))
