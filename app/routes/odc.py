from flask import Blueprint, render_template, request, redirect, url_for

from app.models.connection import Connection
from app.utils.status import status_slug
from app.utils.network_data import get_area_options, STATIC_AREA_OPTIONS as AREA_OPTIONS
from app.utils.access import view_only_mode

odc_bp = Blueprint("odc", __name__)

@odc_bp.route("/odc/<path:rack>/<int:panel>")
def odc_page(rack, panel):

    odc_name = rack

    area_options = get_area_options()

    area = request.args.get("area", "TSM")

    if area not in area_options:
        area = "TSM"

    mode = view_only_mode(request.args.get("mode", "view"))

    racks_query = (
        Connection.query
        .with_entities(Connection.odc_name)
        .filter(Connection.odc_name != None)
    )

    if area:
        racks_query = racks_query.filter(Connection.area == area)

    odc_racks = (
        racks_query
        .distinct()
        .order_by(Connection.odc_name)
        .all()
    )

    odc_racks = [r[0] for r in odc_racks]

    if not odc_racks:
        return render_template(
            "network/odc.html",
            rack=odc_name,
            odc_name=odc_name,
            odc_racks=[],
            panel=panel,
            used_ports={},
            area=area,
            area_options=area_options,
            mode=mode,
        )

    if odc_name not in odc_racks:
        return redirect(
            url_for(
                "odc.odc_page",
                rack=odc_racks[0],
                panel=panel,
                area=area if area else None,
                mode=mode,
            )
        )

    data = Connection.query.filter_by(
        odc_name=odc_name,
        odc_panel=f"PANEL-{panel}"
    ).all()

    used_ports = {}

    for item in data:
        used_ports[item.odc_port] = {
            "id": item.id,
            "status": status_slug(item.feeder_core_status),
            "label": item.feeder_core_status or "Belum ada data",
        }

    return render_template(
        "network/odc.html",
        rack=odc_name,
        odc_name=odc_name,
        odc_racks=odc_racks,
        panel=panel,
        used_ports=used_ports,
        area=area,
        area_options=area_options,
        mode=mode,
    )