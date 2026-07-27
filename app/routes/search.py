from flask import Blueprint, render_template, request
from sqlalchemy import or_

from app.models.connection import Connection

search_bp = Blueprint(
    "search",
    __name__
)


def normalize_keyword(keyword):

    keyword = keyword.strip().upper()

    if "EA" in keyword:

        number = keyword.split("EA")[-1].replace("-", "")

        if number.isdigit():

            return "EA", f"EA-{int(number):02d}"

        return "EA", keyword

    if "OA" in keyword:

        number = keyword.split("OA")[-1].replace("-", "")

        if number.isdigit():

            return "OA", f"OA-{int(number):02d}"

        return "OA", keyword

    if "GPON" in keyword:

        return "GPON", keyword

    if "ODC" in keyword:

        return "ODC", keyword

    return None, keyword


@search_bp.route("/search")
def search_page():

    keyword = request.args.get(
        "keyword",
        ""
    ).strip()

    mode = request.args.get(
        "mode",
        "all"
    )

    display_data = []

    device, keyword = normalize_keyword(keyword)

    if not keyword:

        return render_template(

            "network/search.html",

            keyword="",

            mode=mode,

            display_data=[]

        )
    # =====================================
    # EA
    # =====================================

    if device == "EA":

        results = Connection.query.filter(
            Connection.ea_rack.ilike(f"%{keyword}%")
        ).all()

        used_ports = {}

        for row in results:

            if (
                row.ea_panel
                and row.ea_slot is not None
                and row.ea_port is not None
            ):

                used_ports[
                    (
                        row.ea_panel,
                        row.ea_slot,
                        row.ea_port
                    )
                ] = row


        for panel in range(1, 8):

            panel_name = f"PANEL-{panel}"

            for slot in range(1, 25):

                for port in range(1, 7):

                    row = used_ports.get(

                        (
                            panel_name,
                            slot,
                            port
                        )

                    )

                    status = (
                        "Terpakai"
                        if row
                        else
                        "Kosong"
                    )

                    if (
                        mode == "used"
                        and status == "Kosong"
                    ):
                        continue

                    if (
                        mode == "empty"
                        and status == "Terpakai"
                    ):
                        continue

                    trace = None

                    if row:

                        trace = {

                            "connection_id": row.id,

                            "ea_rack": row.ea_rack,
                            "ea_panel": row.ea_panel,
                            "ea_slot": row.ea_slot,
                            "ea_port": row.ea_port,

                            "oa_rack": row.oa_rack,
                            "oa_panel": row.oa_panel,
                            "oa_slot": row.oa_slot,
                            "oa_port": row.oa_port,

                            "feeder": row.feeder_name,
                            "core": row.odc_feeder_core,

                            "odc": row.odc_name,
                            "odc_panel": row.odc_panel,
                            "odc_port": row.odc_port,

                            "gpon": row.olt,
                            "gpon_slot": row.olt_slot,
                            "gpon_port": row.olt_port

                        }

                    display_data.append(

                        {

                            "panel": panel_name,

                            "slot": slot,

                            "port": port,

                            "status": status,

                            "trace": trace

                        }

                    )
    # =====================================
    # OA
    # =====================================

    elif device == "OA":

        results = Connection.query.filter(
            Connection.oa_rack.ilike(f"%{keyword}%")
        ).all()

        used_ports = {}

        for row in results:

            if (
                row.oa_panel
                and row.oa_slot is not None
                and row.oa_port is not None
            ):

                used_ports[
                    (
                        row.oa_panel,
                        row.oa_slot,
                        row.oa_port
                    )
                ] = row

        for panel in range(1, 8):

            panel_name = f"PANEL-{panel}"

            for slot in range(1, 25):

                for port in range(1, 7):

                    row = used_ports.get(
                        (
                            panel_name,
                            slot,
                            port
                        )
                    )

                    status = "Terpakai" if row else "Kosong"

                    if mode == "used" and status == "Kosong":
                        continue

                    if mode == "empty" and status == "Terpakai":
                        continue

                    trace = None

                    if row:

                        trace = {

                            "connection_id": row.id,

                            "ea_rack": row.ea_rack,
                            "ea_panel": row.ea_panel,
                            "ea_slot": row.ea_slot,
                            "ea_port": row.ea_port,

                            "oa_rack": row.oa_rack,
                            "oa_panel": row.oa_panel,
                            "oa_slot": row.oa_slot,
                            "oa_port": row.oa_port,

                            "feeder": row.feeder_name,
                            "core": row.odc_feeder_core,

                            "odc": row.odc_name,
                            "odc_panel": row.odc_panel,
                            "odc_port": row.odc_port,

                            "gpon": row.olt,
                            "gpon_slot": row.olt_slot,
                            "gpon_port": row.olt_port

                        }

                    display_data.append({

                        "panel": panel_name,

                        "slot": slot,

                        "port": port,

                        "status": status,

                        "trace": trace

                    })
    # =====================================
    # GPON
    # =====================================

    elif device == "GPON":

        results = Connection.query.filter(
            Connection.olt.ilike(f"%{keyword}%")
        ).all()

        used_ports = {}

        for row in results:

            if (
                row.olt_slot is not None
                and row.olt_port is not None
            ):

                used_ports[
                    (
                        row.olt_slot,
                        row.olt_port
                    )
                ] = row

        for slot in range(1, 19):

            for port in range(1, 17):

                row = used_ports.get(
                    (
                        slot,
                        port
                    )
                )

                status = "Terpakai" if row else "Kosong"

                if mode == "used" and status == "Kosong":
                    continue

                if mode == "empty" and status == "Terpakai":
                    continue

                trace = None

                if row:

                    trace = {

                        "connection_id": row.id,

                        "ea_rack": row.ea_rack,
                        "ea_panel": row.ea_panel,
                        "ea_slot": row.ea_slot,
                        "ea_port": row.ea_port,

                        "oa_rack": row.oa_rack,
                        "oa_panel": row.oa_panel,
                        "oa_slot": row.oa_slot,
                        "oa_port": row.oa_port,

                        "feeder": row.feeder_name,
                        "core": row.odc_feeder_core,

                        "odc": row.odc_name,
                        "odc_panel": row.odc_panel,
                        "odc_port": row.odc_port,

                        "gpon": row.olt,
                        "gpon_slot": row.olt_slot,
                        "gpon_port": row.olt_port
                    }

                display_data.append({

                    "panel": "-",

                    "slot": slot,

                    "port": port,

                    "status": status,

                    "trace": trace

                })
    # =====================================
    # ODC
    # =====================================

    elif device == "ODC":

        results = Connection.query.filter(
            Connection.odc_name.ilike(f"%{keyword}%")
        ).all()

        used_ports = {}

        for row in results:

            if (
                row.odc_panel
                and row.odc_port is not None
            ):

                used_ports[
                    (
                        row.odc_panel,
                        row.odc_port
                    )
                ] = row

        for panel in range(1, 9):

            panel_name = f"PANEL-{panel}"

            for port in range(1, 13):

                row = used_ports.get(
                    (
                        panel_name,
                        port
                    )
                )

                status = "Terpakai" if row else "Kosong"

                if mode == "used" and status == "Kosong":
                    continue

                if mode == "empty" and status == "Terpakai":
                    continue

                trace = None

                if row:

                    trace = {

                        "connection_id": row.id,

                        "ea_rack": row.ea_rack,
                        "ea_panel": row.ea_panel,
                        "ea_slot": row.ea_slot,
                        "ea_port": row.ea_port,

                        "oa_rack": row.oa_rack,
                        "oa_panel": row.oa_panel,
                        "oa_slot": row.oa_slot,
                        "oa_port": row.oa_port,

                        "feeder": row.feeder_name,
                        "core": row.odc_feeder_core,

                        "odc": row.odc_name,
                        "odc_panel": row.odc_panel,
                        "odc_port": row.odc_port,

                        "gpon": row.olt,
                        "gpon_slot": row.olt_slot,
                        "gpon_port": row.olt_port

                    }

                display_data.append({

                    "panel": panel_name,

                    "slot": "-",

                    "port": port,

                    "status": status,

                    "trace": trace

                })

    return render_template(

        "network/search.html",

        keyword=keyword,

        mode=mode,

        device=device,

        display_data=display_data

    )