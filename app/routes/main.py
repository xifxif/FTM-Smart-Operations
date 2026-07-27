from flask import Blueprint, render_template
from sqlalchemy import func

from app.models.connection import Connection
from app.utils.network_data import get_all_sto_codes

main = Blueprint("main", __name__)


def _count_by(column):
    """Hitung jumlah baris per nilai kolom (dipakai untuk data grafik
    Dashboard). Nilai kosong/None diabaikan."""

    rows = (
        Connection.query
        .with_entities(column, func.count(Connection.id))
        .filter(column.isnot(None))
        .group_by(column)
        .order_by(column)
        .all()
    )

    return {str(label): total for label, total in rows}


@main.route("/")
def dashboard():

    total_sto = len(get_all_sto_codes())

    total_gpon = (
        Connection.query
        .with_entities(Connection.olt)
        .filter(Connection.olt.isnot(None))
        .distinct()
        .count()
    )

    total_ea = (
        Connection.query
        .with_entities(Connection.ea_rack)
        .filter(Connection.ea_rack.isnot(None))
        .distinct()
        .count()
    )

    total_oa = (
        Connection.query
        .with_entities(Connection.oa_rack)
        .filter(Connection.oa_rack.isnot(None))
        .distinct()
        .count()
    )

    total_odc = (
        Connection.query
        .with_entities(Connection.odc_name)
        .filter(Connection.odc_name.isnot(None))
        .distinct()
        .count()
    )

    total_connections = Connection.query.count()

    # Sebaran jumlah record koneksi per area (dipakai untuk diagram
    # batang di Dashboard, selalu tampil tanpa perlu diklik).
    area_chart = _count_by(Connection.area)

    return render_template(
        "dashboard.html",
        total_sto=total_sto,
        total_gpon=total_gpon,
        total_ea=total_ea,
        total_oa=total_oa,
        total_odc=total_odc,
        total_connections=total_connections,
        area_chart=area_chart,
    )