from flask import Blueprint, render_template, request, redirect, url_for

from app.models.connection import Connection
from app.utils.status import status_slug
from app.utils.network_data import get_area_options, STATIC_AREA_OPTIONS as AREA_OPTIONS
from app.utils.access import view_only_mode

oa_bp = Blueprint("oa", __name__)

@oa_bp.route("/oa/<path:rack>/<int:panel>")
def oa_page(rack, panel):
    area_options = get_area_options()

    area = request.args.get("area", "TSM")

    if area not in area_options:
        area = "TSM"

    mode = view_only_mode(request.args.get("mode", "view"))

    racks_query = (
        Connection.query
        .with_entities(Connection.oa_rack)
        .filter(Connection.oa_rack.isnot(None))
    )

    if area:
        racks_query = racks_query.filter(Connection.area == area)

    oa_racks = (
        racks_query
        .distinct()
        .order_by(Connection.oa_rack)
        .all()
    )

    oa_racks = [r[0] for r in oa_racks]

    if not oa_racks:
        return render_template(
            "network/oa.html",
            rack=rack,
            rack_name=rack,
            oa_racks=[],
            panel=panel,
            used_ports={},
            area=area,
            area_options=area_options,
            mode=mode,
        )

    if rack not in oa_racks:
        return redirect(
            url_for(
                "oa.oa_page",
                rack=oa_racks[0],
                panel=panel,
                area=area if area else None,
                mode=mode,
            )
        )

    data = Connection.query.filter_by(
        oa_rack=rack,
        oa_panel=f"PANEL-{panel}"
    ).all()

    used_ports = {}

    for item in data:
        used_ports[(item.oa_slot, item.oa_port)] = {
            "id": item.id,
            "status": status_slug(item.feeder_core_status),
            "label": item.feeder_core_status or "Belum ada data",
        }

    return render_template(
        "network/oa.html",
        rack=rack,
        rack_name=rack,
        oa_racks=oa_racks,
        panel=panel,
        used_ports=used_ports,
        area=area,
        area_options=area_options,
        mode=mode,
    )