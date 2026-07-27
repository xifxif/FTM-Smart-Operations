from flask import Blueprint, render_template, request, redirect, url_for

from app import db
from app.models.connection import Connection
from app.utils.access import permission_required, CAN_EDIT_CONNECTION, CAN_MANAGE_ALL

connection_bp = Blueprint(
    "connection",
    __name__
)

# Nama field & tipe data yang boleh diisi lewat form CRUD.
FIELD_TYPES = {
    "sto": str,

    "olt": str,
    "olt_slot": int,
    "olt_port": int,

    "ea_rack": str,
    "ea_panel": str,
    "ea_slot": int,
    "ea_port": int,

    "oa_rack": str,
    "oa_panel": str,
    "oa_slot": int,
    "oa_port": int,

    "feeder_name": str,
    "feeder_kap": int,
    "feeder_core": int,
    "feeder_otdr_jarak": float,
    "feeder_otdr_redaman": float,
    "feeder_core_status": str,
    "feeder_name_odc": str,

    "odc_name": str,
    "odc_panel": str,
    "odc_port": int,
    "odc_feeder_core": int,

    "keterangan": str,
}

# redirect ke halaman panel yang sama setelah tambah/edit koneksi (gpon : sto, olt, region, mode, ea/oa/odc : rack, panel, area)
PANEL_BACKS = ("ea", "oa", "odc")


def _cast(raw_value, caster):
    if raw_value is None:
        return None

    if isinstance(raw_value, str):
        raw_value = raw_value.strip()

    if raw_value == "":
        return None

    if caster is int:
        try:
            return int(raw_value)
        except (TypeError, ValueError):
            return None

    if caster is float:
        try:
            return float(raw_value)
        except (TypeError, ValueError):
            return None

    return raw_value


def _apply_form(connection, form_data):
    for field, caster in FIELD_TYPES.items():
        if field not in form_data:
            continue
        setattr(connection, field, _cast(form_data.get(field), caster))


def _build_from_args(args):
    connection = Connection()

    for field, caster in FIELD_TYPES.items():
        setattr(connection, field, _cast(args.get(field), caster))

    return connection


def _back_context(args):
    return {
        "back": args.get("back"),

        "sto": args.get("sto"),
        "olt": args.get("olt"),
        "region": args.get("region"),
        "gpon_mode": args.get("mode", "view"),

        "rack": args.get("rack"),
        "panel": args.get("panel"),
        "area": args.get("area"),
    }


def _nav_from_form(form):
    return {
        "back": form.get("nav_back"),

        "sto": form.get("nav_sto"),
        "olt": form.get("nav_olt"),
        "region": form.get("nav_region"),
        "mode": form.get("nav_mode", "view"),

        "rack": form.get("nav_rack"),
        "panel": form.get("nav_panel"),
        "area": form.get("nav_area"),
    }


def _redirect_after_save(connection, nav):
    if nav.get("back") == "gpon":

        sto = nav.get("sto") or connection.sto
        olt = nav.get("olt") or connection.olt

        if sto and olt:
            return redirect(
                url_for(
                    "gpon.gpon_page",
                    sto=sto,
                    olt=olt,
                    region=nav.get("region"),
                    mode=nav.get("mode", "view"),
                )
            )

    if nav.get("back") in PANEL_BACKS and nav.get("rack"):
        return redirect(
            url_for(
                f"{nav['back']}.{nav['back']}_page",
                rack=nav.get("rack"),
                panel=nav.get("panel"),
                area=nav.get("area"),
            )
        )

    return redirect(
        url_for("connection.connection_detail", id=connection.id)
    )


@connection_bp.route("/connection/<int:id>")
def connection_detail(id):

    connection = Connection.query.get_or_404(id)

    return render_template(
        "network/connection_detail.html",
        connection=connection,
        **_back_context(request.args)
    )


@connection_bp.route("/connection/new", methods=["GET", "POST"])
@permission_required(*CAN_EDIT_CONNECTION)
def connection_new():

    if request.method == "POST":

        connection = Connection()
        _apply_form(connection, request.form)

        db.session.add(connection)
        db.session.commit()

        return _redirect_after_save(connection, _nav_from_form(request.form))

    connection = _build_from_args(request.args)

    return render_template(
        "network/connection_form.html",
        connection=connection,
        mode="create",
        **_back_context(request.args)
    )


@connection_bp.route("/connection/<int:id>/edit", methods=["GET", "POST"])
@permission_required(*CAN_EDIT_CONNECTION)
def connection_edit(id):

    connection = Connection.query.get_or_404(id)

    if request.method == "POST":

        _apply_form(connection, request.form)
        db.session.commit()

        return _redirect_after_save(connection, _nav_from_form(request.form))

    return render_template(
        "network/connection_form.html",
        connection=connection,
        mode="edit",
        **_back_context(request.args)
    )


@connection_bp.route("/connection/<int:id>/delete", methods=["POST"])
@permission_required(*CAN_MANAGE_ALL)
def connection_delete(id):

    connection = Connection.query.get_or_404(id)

    sto = connection.sto
    olt = connection.olt

    db.session.delete(connection)
    db.session.commit()

    nav = _nav_from_form(request.form)

    if nav.get("back") == "gpon" and sto and olt:
        return redirect(
            url_for(
                "gpon.gpon_page",
                sto=sto,
                olt=olt,
                region=nav.get("region"),
                mode=nav.get("mode", "view"),
            )
        )

    if nav.get("back") in PANEL_BACKS and nav.get("rack"):
        return redirect(
            url_for(
                f"{nav['back']}.{nav['back']}_page",
                rack=nav.get("rack"),
                panel=nav.get("panel"),
                area=nav.get("area"),
            )
        )

    return redirect(url_for("main.dashboard"))