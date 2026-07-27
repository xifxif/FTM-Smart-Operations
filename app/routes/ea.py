from flask import Blueprint, render_template, request, redirect, url_for

from app.models.connection import Connection
from app.utils.status import status_slug
from app.utils.network_data import get_area_options, STATIC_AREA_OPTIONS as AREA_OPTIONS
from app.utils.access import view_only_mode

ea_bp = Blueprint("ea", __name__)

@ea_bp.route("/ea/<path:rack>/<int:panel>")
def ea_page(rack, panel):
    area_options = get_area_options()

    area = request.args.get("area", "TSM")

    if area not in area_options:
        area = "TSM"

    mode = view_only_mode(request.args.get("mode", "view"))

    racks_query = (
        Connection.query
        .with_entities(Connection.ea_rack)
        .filter(Connection.ea_rack.isnot(None))
    )

    if area:
        racks_query = racks_query.filter(Connection.area == area)

    ea_racks = (
        racks_query
        .distinct()
        .order_by(Connection.ea_rack)
        .all()
    )

    ea_racks = [r[0] for r in ea_racks]

    if not ea_racks:
        return render_template(
            "network/ea.html",
            rack=rack,
            rack_name=rack,
            ea_racks=[],
            panel=panel,
            used_ports={},
            area=area,
            area_options=area_options,
            mode=mode,
        )

    if rack not in ea_racks:
        return redirect(
            url_for(
                "ea.ea_page",
                rack=ea_racks[0],
                panel=panel,
                area=area if area else None,
                mode=mode,
            )
        )

    data = Connection.query.filter_by(
        ea_rack=rack,
        ea_panel=f"PANEL-{panel}"
    ).all()

    used_ports = {}

    for item in data:
        used_ports[(item.ea_slot, item.ea_port)] = {
            "id": item.id,
            "status": status_slug(item.feeder_core_status),
            "label": item.feeder_core_status or "Belum ada data",
        }

    return render_template(
        "network/ea.html",
        rack=rack,
        rack_name=rack,
        ea_racks=ea_racks,
        panel=panel,
        used_ports=used_ports,
        area=area,
        area_options=area_options,
        mode=mode,
    )