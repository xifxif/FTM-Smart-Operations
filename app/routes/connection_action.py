from flask import (
    Blueprint,
    request,
    redirect,
    url_for,
    session,
    render_template,
    flash,
)

from app import db
from app.models.connection import Connection
from app.routes.connection import _apply_form, _cast
from app.utils.network_data import get_regions, area_for_sto as _area_for_sto
from app.utils.access import permission_required, CAN_EDIT_CONNECTION

# Blueprint ini punya 2 kelompok fitur:
#
# A) EDIT PORT KONEKSI YANG SUDAH ADA (dari halaman Detail Koneksi)
#   1. Tombol "Edit GPON/EA/OA/ODC" di Detail Koneksi memanggil
#      edit_xxx(id) di bawah ini -> menyimpan id koneksi yang sedang
#      diedit ke session, lalu redirect ke halaman panel terkait
#      (gpon/ea/oa/odc) dengan mode='edit_xxx'.
#   2. Di halaman panel tersebut (mode edit_xxx), HANYA kotak/port yang
#      masih kosong (abu-abu) yang bisa diklik — warna & status port
#      lain tetap seperti biasa, tidak ada input manual sama sekali.
#   3. Klik port kosong -> save_edit_xxx() menyimpan pilihan tsb ke
#      koneksi yang sedang diedit, lalu otomatis redirect balik ke
#      halaman Detail Koneksi dengan data yang sudah berubah.
#
# B) WIZARD TAMBAH KONEKSI BARU (klik kotak kosong/kosong-baik di halaman panel)
#   1. Klik port kosong (abu-abu) atau Kosong Baik (kuning) di GPON/EA/OA/ODC
#      (mode 'view'/'add') memanggil wizard_pick_xxx() -> menyimpan pilihan
#      itu ke session["add_wizard"], lalu redirect ke halaman panel
#      BERIKUTNYA yang belum dipilih.
#   2. Urutan tetap: ODC -> OA -> EA -> GPON. Setelah ke-4nya dipilih,
#      diarahkan ke halaman Review untuk mengisi Feeder & Keterangan
#      saja (tanpa input port manual), lalu disimpan sebagai koneksi baru.

action_bp = Blueprint("action", __name__)


WIZARD_KEY = "add_wizard"
WIZARD_ORDER = ["odc", "oa", "ea", "gpon"]
WIZARD_LABELS = {
    "gpon": "OLT / GPON",
    "ea": "EA",
    "oa": "OA",
    "odc": "ODC",
}


def _first_value(query):
    row = query.first()
    return row[0] if row else None


def _first_olt(sto):
    return _first_value(
        Connection.query
        .with_entities(Connection.olt)
        .filter(
            Connection.olt.isnot(None),
            Connection.olt.like("GPON%"),
            Connection.sto == sto,
        )
        .distinct()
        .order_by(Connection.olt)
    )


def _first_rack(column, area):
    return _first_value(
        Connection.query
        .with_entities(column)
        .filter(column.isnot(None), Connection.area == area)
        .distinct()
        .order_by(column)
    )


def _first_sto_for_area(area):
    """Kebalikan dari _area_for_sto(): cari salah satu STO yang
    termasuk area tsb, dipakai supaya langkah GPON di wizard tetap
    berada di area/wilayah yang sama dengan yang sudah dipilih di
    langkah ODC/OA/EA sebelumnya (bukan lompat balik ke default TSM)."""

    if not area:
        return None

    # Coba dari data koneksi yang sudah ada dulu (paling akurat).
    sto = _first_value(
        Connection.query
        .with_entities(Connection.sto)
        .filter(Connection.area == area, Connection.sto.isnot(None))
        .distinct()
        .order_by(Connection.sto)
    )

    if sto:
        return sto

    # Fallback: pakai daftar wilayah (bawaan sistem + Tambah STO) kalau
    # belum ada data koneksi sama sekali untuk area tsb.
    for stos in get_regions().values():
        if stos and (stos[0] == area or area in stos):
            return stos[0]

    return None


def _new_wizard(sto=None, region=None, area=None):
    return {
        "sto": sto,
        "region": region,
        "area": area,
        "done": [],
        "gpon": {},
        "ea": {},
        "oa": {},
        "odc": {},
    }


def _get_wizard():
    return session.get(WIZARD_KEY)


def _save_wizard(wizard):
    session[WIZARD_KEY] = wizard


def _wizard_next_section(wizard):
    for section in WIZARD_ORDER:
        if section not in wizard["done"]:
            return section
    return None


def _goto_section(section, wizard):

    if section == "gpon":

        sto = wizard.get("sto") or _first_sto_for_area(wizard.get("area")) or "TSM"
        olt = _first_olt(sto)

        if not olt:
            flash(f"Belum ada data GPON untuk STO {sto}.", "warning")
            return redirect(url_for("main.dashboard"))

        return redirect(
            url_for(
                "gpon.gpon_page",
                sto=sto,
                olt=olt,
                region=wizard.get("region"),
                mode="add",
            )
        )

    if section in ("ea", "oa", "odc"):

        area = wizard.get("area") or "TSM"
        column = {
            "ea": Connection.ea_rack,
            "oa": Connection.oa_rack,
            "odc": Connection.odc_name,
        }[section]

        rack = _first_rack(column, area)

        if not rack:
            flash(
                f"Belum ada data {WIZARD_LABELS[section]} untuk area {area}.",
                "warning",
            )
            return redirect(url_for("main.dashboard"))

        return redirect(
            url_for(
                f"{section}.{section}_page",
                rack=rack,
                panel=1,
                area=area,
                mode="add",
            )
        )

    return redirect(url_for("action.wizard_review"))


def _goto_next(wizard):
    _save_wizard(wizard)

    section = _wizard_next_section(wizard)

    if section is None:
        return redirect(url_for("action.wizard_review"))

    return _goto_section(section, wizard)


def _nav_args():
    """Ambil parameter navigasi dari query string saat tombol Edit
    ditekan, supaya setelah selesai memilih port, halaman Detail
    Koneksi bisa dibuka lagi dengan konteks (tombol "Kembali ke ...")
    yang sama seperti sebelumnya."""

    return {
        "back": request.args.get("back"),
        "sto": request.args.get("sto"),
        "olt": request.args.get("olt"),
        "region": request.args.get("region"),
        "mode": request.args.get("gpon_mode", "view"),
        "rack": request.args.get("rack"),
        "panel": request.args.get("panel"),
        "area": request.args.get("area"),
    }


def _panel_int(value):
    """Ubah 'PANEL-3' atau '3' menjadi angka 3."""

    if value is None:
        return None

    value = str(value).replace("PANEL-", "").strip()

    try:
        return int(value)
    except ValueError:
        return None


def _absorb_placeholder(absorb_id, keep_id=None):
    """Kotak kuning "Kosong Baik" adalah port yang sudah ada baris
    Connection-nya di database (biasanya dari hasil import), tapi
    belum benar-benar dipakai untuk satu layanan. Begitu kotak itu
    dipilih (baik lewat wizard tambah koneksi, maupun lewat edit
    port), baris placeholder itu "diserap" alias dihapus supaya tidak
    ada dua baris berbeda yang berebut slot/port yang sama.

    `keep_id` dipakai untuk jaga-jaga: kalau absorb_id ternyata sama
    dengan koneksi yang sedang diedit sendiri, jangan dihapus."""

    if not absorb_id:
        return

    try:
        absorb_id = int(absorb_id)
    except (TypeError, ValueError):
        return

    if keep_id and absorb_id == int(keep_id):
        return

    placeholder = Connection.query.get(absorb_id)

    if placeholder is not None:
        db.session.delete(placeholder)


def _reject_edit_area(section, connection):
    """Dipanggil saat user sedang memindahkan salah satu kaki (GPON/EA/
    OA/ODC) koneksi yang SUDAH ADA, tapi kotak yang diklik ternyata ada
    di area/wilayah yang beda dari area koneksi itu sendiri. Area suatu
    koneksi tidak boleh berubah cuma gara-gara pindah 1 kaki port,
    jadi pilihan itu ditolak dan user dikembalikan ke halaman panel
    yang benar (area sesuai koneksi aslinya), masih dalam mode edit."""

    flash(
        f"Koneksi ini areanya {connection.area or '-'}. "
        f"Tidak bisa memindahkan port ke area lain.",
        "danger",
    )

    nav = session.get("edit_port_nav", {}) or {}

    if section == "gpon":
        return redirect(
            url_for(
                "gpon.gpon_page",
                sto=connection.sto,
                olt=connection.olt,
                region=nav.get("region"),
                mode="edit_gpon",
            )
        )

    rack = {
        "ea": connection.ea_rack,
        "oa": connection.oa_rack,
        "odc": connection.odc_name,
    }[section]

    panel = {
        "ea": connection.ea_panel,
        "oa": connection.oa_panel,
        "odc": connection.odc_panel,
    }[section]

    return redirect(
        url_for(
            f"{section}.{section}_page",
            rack=rack,
            panel=_panel_int(panel) or 1,
            area=connection.area,
            mode=f"edit_{section}",
        )
    )


def _redirect_to_detail(connection_id, nav):
    return redirect(
        url_for(
            "connection.connection_detail",
            id=connection_id,
            back=nav.get("back"),
            sto=nav.get("sto"),
            olt=nav.get("olt"),
            region=nav.get("region"),
            mode=nav.get("mode"),
            rack=nav.get("rack"),
            panel=nav.get("panel"),
            area=nav.get("area"),
        )
    )


@action_bp.route("/connection/edit-port/cancel")
@permission_required(*CAN_EDIT_CONNECTION)
def cancel_edit_port():
    """Batal memilih port baru, kembali ke Detail Koneksi apa adanya."""

    connection_id = session.pop("edit_port_id", None)
    nav = session.pop("edit_port_nav", {}) or {}

    if not connection_id:
        return redirect(url_for("main.dashboard"))

    return _redirect_to_detail(connection_id, nav)


# =====================================
# GPON (OLT / Slot / Port)
# =====================================

@action_bp.route("/connection/<int:id>/edit-port/gpon")
@permission_required(*CAN_EDIT_CONNECTION)
def edit_gpon(id):

    connection = Connection.query.get_or_404(id)

    session["edit_port_id"] = connection.id
    nav = _nav_args()
    session["edit_port_nav"] = nav

    return redirect(
        url_for(
            "gpon.gpon_page",
            sto=connection.sto,
            olt=connection.olt,
            region=nav.get("region"),
            mode="edit_gpon",
        )
    )


@action_bp.route("/connection/edit-port/gpon/save")
@permission_required(*CAN_EDIT_CONNECTION)
def save_edit_gpon():

    connection_id = session.get("edit_port_id")

    if not connection_id:
        return redirect(url_for("main.dashboard"))

    connection = Connection.query.get_or_404(connection_id)

    picked_area = _area_for_sto(request.args.get("sto"))

    if connection.area and picked_area and picked_area != connection.area:
        return _reject_edit_area("gpon", connection)

    connection.olt = request.args.get("olt")
    connection.olt_slot = int(request.args.get("olt_slot"))
    connection.olt_port = int(request.args.get("olt_port"))

    connection.feeder_core_status = "Isi Terpakai"

    _absorb_placeholder(request.args.get("absorb_id"), keep_id=connection.id)

    db.session.commit()

    session.pop("edit_port_id", None)
    nav = session.pop("edit_port_nav", {}) or {}

    return _redirect_to_detail(connection.id, nav)


# =====================================
# EA (Rack / Panel / Slot / Port)
# =====================================

@action_bp.route("/connection/<int:id>/edit-port/ea")
@permission_required(*CAN_EDIT_CONNECTION)
def edit_ea(id):

    connection = Connection.query.get_or_404(id)

    session["edit_port_id"] = connection.id
    nav = _nav_args()
    session["edit_port_nav"] = nav

    return redirect(
        url_for(
            "ea.ea_page",
            rack=connection.ea_rack,
            panel=_panel_int(connection.ea_panel) or 1,
            area=connection.area,
            mode="edit_ea",
        )
    )


@action_bp.route("/connection/edit-port/ea/save")
@permission_required(*CAN_EDIT_CONNECTION)
def save_edit_ea():

    connection_id = session.get("edit_port_id")

    if not connection_id:
        return redirect(url_for("main.dashboard"))

    connection = Connection.query.get_or_404(connection_id)

    picked_area = request.args.get("area")

    if connection.area and picked_area and picked_area != connection.area:
        return _reject_edit_area("ea", connection)

    connection.ea_rack = request.args.get("rack")
    connection.ea_panel = request.args.get("panel")
    connection.ea_slot = int(request.args.get("slot"))
    connection.ea_port = int(request.args.get("port"))

    connection.feeder_core_status = "Isi Terpakai"

    _absorb_placeholder(request.args.get("absorb_id"), keep_id=connection.id)

    db.session.commit()

    session.pop("edit_port_id", None)
    nav = session.pop("edit_port_nav", {}) or {}

    return _redirect_to_detail(connection.id, nav)


# =====================================
# OA (Rack / Panel / Slot / Port)
# =====================================

@action_bp.route("/connection/<int:id>/edit-port/oa")
@permission_required(*CAN_EDIT_CONNECTION)
def edit_oa(id):

    connection = Connection.query.get_or_404(id)

    session["edit_port_id"] = connection.id
    nav = _nav_args()
    session["edit_port_nav"] = nav

    return redirect(
        url_for(
            "oa.oa_page",
            rack=connection.oa_rack,
            panel=_panel_int(connection.oa_panel) or 1,
            area=connection.area,
            mode="edit_oa",
        )
    )


@action_bp.route("/connection/edit-port/oa/save")
@permission_required(*CAN_EDIT_CONNECTION)
def save_edit_oa():

    connection_id = session.get("edit_port_id")

    if not connection_id:
        return redirect(url_for("main.dashboard"))

    connection = Connection.query.get_or_404(connection_id)

    picked_area = request.args.get("area")

    if connection.area and picked_area and picked_area != connection.area:
        return _reject_edit_area("oa", connection)

    connection.oa_rack = request.args.get("rack")
    connection.oa_panel = request.args.get("panel")
    connection.oa_slot = int(request.args.get("slot"))
    connection.oa_port = int(request.args.get("port"))

    connection.feeder_core_status = "Isi Terpakai"

    _absorb_placeholder(request.args.get("absorb_id"), keep_id=connection.id)

    db.session.commit()

    session.pop("edit_port_id", None)
    nav = session.pop("edit_port_nav", {}) or {}

    return _redirect_to_detail(connection.id, nav)


# =====================================
# ODC (Nama ODC / Panel / Port)
# =====================================

@action_bp.route("/connection/<int:id>/edit-port/odc")
@permission_required(*CAN_EDIT_CONNECTION)
def edit_odc(id):

    connection = Connection.query.get_or_404(id)

    session["edit_port_id"] = connection.id
    nav = _nav_args()
    session["edit_port_nav"] = nav

    return redirect(
        url_for(
            "odc.odc_page",
            rack=connection.odc_name,
            panel=_panel_int(connection.odc_panel) or 1,
            area=connection.area,
            mode="edit_odc",
        )
    )


@action_bp.route("/connection/edit-port/odc/save")
@permission_required(*CAN_EDIT_CONNECTION)
def save_edit_odc():

    connection_id = session.get("edit_port_id")

    if not connection_id:
        return redirect(url_for("main.dashboard"))

    connection = Connection.query.get_or_404(connection_id)

    picked_area = request.args.get("area")

    if connection.area and picked_area and picked_area != connection.area:
        return _reject_edit_area("odc", connection)

    connection.odc_name = request.args.get("odc_name")
    connection.odc_panel = request.args.get("panel")
    connection.odc_port = int(request.args.get("port"))

    connection.feeder_core_status = "Isi Terpakai"

    _absorb_placeholder(request.args.get("absorb_id"), keep_id=connection.id)

    db.session.commit()

    session.pop("edit_port_id", None)
    nav = session.pop("edit_port_nav", {}) or {}

    return _redirect_to_detail(connection.id, nav)


# =====================================
# WIZARD TAMBAH KONEKSI BARU
# (klik kotak kosong di GPON/EA/OA/ODC, urutan GPON -> EA -> OA -> ODC)
# =====================================

@action_bp.route("/wizard/add/start")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_start():
    """Dipanggil dari menu "Tambah Koneksi" di sidebar. Mulai wizard
    dari awal, urutan ODC -> OA -> EA -> GPON.

    Area/STO SENGAJA tidak dikunci di sini (dibiarkan None). Halaman
    ODC pertama tetap tampil dengan default TSM (lihat _goto_section),
    tapi dropdown Area/STO di halaman itu masih bisa diganti bebas
    oleh user. Area/STO baru benar-benar terkunci setelah port ODC
    pertama dipilih (lihat wizard_pick_odc), sama seperti mekanisme
    locking yang sudah berjalan di step OA/EA/GPON berikutnya."""

    session.pop(WIZARD_KEY, None)

    wizard = _new_wizard()
    _save_wizard(wizard)

    return _goto_section("odc", wizard)


@action_bp.route("/wizard/add/cancel")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_cancel():
    session.pop(WIZARD_KEY, None)
    return redirect(url_for("main.dashboard"))


@action_bp.route("/wizard/add/pick/gpon")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_pick_gpon():

    picked_sto = request.args.get("sto")
    picked_area = _area_for_sto(picked_sto)

    wizard = _get_wizard() or _new_wizard(
        sto=picked_sto,
        region=request.args.get("region"),
        area=picked_area,
    )

    locked_area = wizard.get("area")

    if locked_area and picked_area and picked_area != locked_area:
        flash(
            f"Area Tambah Koneksi sudah terkunci ke {locked_area}. "
            f"Tidak bisa pindah OLT di area lain di tengah proses ini.",
            "danger",
        )
        return _goto_section("gpon", wizard)

    wizard["sto"] = wizard.get("sto") or picked_sto
    wizard["region"] = wizard.get("region") or request.args.get("region")
    wizard["area"] = wizard.get("area") or picked_area

    wizard["gpon"] = {
        "olt": request.args.get("olt"),
        "olt_slot": request.args.get("olt_slot"),
        "olt_port": request.args.get("olt_port"),
        "absorb_id": request.args.get("absorb_id"),
    }

    if "gpon" not in wizard["done"]:
        wizard["done"].append("gpon")

    return _goto_next(wizard)


@action_bp.route("/wizard/add/pick/ea")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_pick_ea():

    picked_area = request.args.get("area")

    wizard = _get_wizard() or _new_wizard(area=picked_area)
    locked_area = wizard.get("area")

    if locked_area and picked_area and picked_area != locked_area:
        flash(
            f"Area Tambah Koneksi sudah terkunci ke {locked_area}. "
            f"Tidak bisa pindah ke area lain di tengah proses ini.",
            "danger",
        )
        return _goto_section("ea", wizard)

    wizard["area"] = wizard.get("area") or picked_area

    wizard["ea"] = {
        "rack": request.args.get("rack"),
        "panel": request.args.get("panel"),
        "slot": request.args.get("slot"),
        "port": request.args.get("port"),
        "absorb_id": request.args.get("absorb_id"),
    }

    if "ea" not in wizard["done"]:
        wizard["done"].append("ea")

    return _goto_next(wizard)


@action_bp.route("/wizard/add/pick/oa")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_pick_oa():

    picked_area = request.args.get("area")

    wizard = _get_wizard() or _new_wizard(area=picked_area)
    locked_area = wizard.get("area")

    if locked_area and picked_area and picked_area != locked_area:
        flash(
            f"Area Tambah Koneksi sudah terkunci ke {locked_area}. "
            f"Tidak bisa pindah ke area lain di tengah proses ini.",
            "danger",
        )
        return _goto_section("oa", wizard)

    wizard["area"] = wizard.get("area") or picked_area

    wizard["oa"] = {
        "rack": request.args.get("rack"),
        "panel": request.args.get("panel"),
        "slot": request.args.get("slot"),
        "port": request.args.get("port"),
        "absorb_id": request.args.get("absorb_id"),
    }

    if "oa" not in wizard["done"]:
        wizard["done"].append("oa")

    return _goto_next(wizard)


@action_bp.route("/wizard/add/pick/odc")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_pick_odc():

    picked_area = request.args.get("area")

    wizard = _get_wizard() or _new_wizard(area=picked_area)
    locked_area = wizard.get("area")

    if locked_area and picked_area and picked_area != locked_area:
        flash(
            f"Area Tambah Koneksi sudah terkunci ke {locked_area}. "
            f"Tidak bisa pindah ke area lain di tengah proses ini.",
            "danger",
        )
        return _goto_section("odc", wizard)

    wizard["area"] = wizard.get("area") or picked_area

    wizard["odc"] = {
        "odc_name": request.args.get("odc_name"),
        "panel": request.args.get("panel"),
        "port": request.args.get("port"),
        "absorb_id": request.args.get("absorb_id"),
    }

    if "odc" not in wizard["done"]:
        wizard["done"].append("odc")

    return _goto_next(wizard)


@action_bp.route("/wizard/add/review")
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_review():

    wizard = _get_wizard()

    if not wizard or _wizard_next_section(wizard) is not None:
        flash("Lengkapi dulu pilihan OLT/EA/OA/ODC sebelum ke langkah Feeder.", "warning")
        return redirect(url_for("main.dashboard"))

    return render_template(
        "network/connection_wizard_review.html",
        wizard=wizard,
        labels=WIZARD_LABELS,
    )


@action_bp.route("/wizard/add/save", methods=["POST"])
@permission_required(*CAN_EDIT_CONNECTION)
def wizard_save():

    wizard = _get_wizard()

    if not wizard or _wizard_next_section(wizard) is not None:
        flash("Sesi tambah koneksi tidak ditemukan atau belum lengkap.", "warning")
        return redirect(url_for("main.dashboard"))

    connection = Connection()

    connection.sto = wizard.get("sto")
    connection.area = wizard.get("area")

    connection.olt = wizard["gpon"].get("olt")
    connection.olt_slot = _cast(wizard["gpon"].get("olt_slot"), int)
    connection.olt_port = _cast(wizard["gpon"].get("olt_port"), int)

    connection.ea_rack = wizard["ea"].get("rack")
    connection.ea_panel = wizard["ea"].get("panel")
    connection.ea_slot = _cast(wizard["ea"].get("slot"), int)
    connection.ea_port = _cast(wizard["ea"].get("port"), int)

    connection.oa_rack = wizard["oa"].get("rack")
    connection.oa_panel = wizard["oa"].get("panel")
    connection.oa_slot = _cast(wizard["oa"].get("slot"), int)
    connection.oa_port = _cast(wizard["oa"].get("port"), int)

    connection.odc_name = wizard["odc"].get("odc_name")
    connection.odc_panel = wizard["odc"].get("panel")
    connection.odc_port = _cast(wizard["odc"].get("port"), int)

    # Feeder & Keterangan diisi manual di halaman Review (satu-satunya
    # form yang tersisa) — port GPON/EA/OA/ODC di atas TIDAK ikut
    # diproses ulang oleh _apply_form karena memang tidak ada di form ini.
    _apply_form(connection, request.form)

    # Koneksi baru ini sudah lengkap ke-4 kakinya (OLT/EA/OA/ODC), jadi
    # portnya otomatis dianggap terpakai (hijau) kecuali user memang
    # sengaja memilih status lain lewat dropdown "Status Core" di
    # halaman Review.
    if not connection.feeder_core_status:
        connection.feeder_core_status = "Isi Terpakai"

    db.session.add(connection)
    db.session.flush()  # supaya connection.id sudah terisi sebelum di-absorb

    # Kalau salah satu langkah wizard memilih kotak kuning "Kosong
    # Baik" (bukan kotak abu-abu kosong), baris placeholder lama untuk
    # slot/port itu perlu dihapus supaya tidak dobel dengan koneksi
    # baru ini.
    for section in WIZARD_ORDER:
        _absorb_placeholder(wizard[section].get("absorb_id"), keep_id=connection.id)

    db.session.commit()

    session.pop(WIZARD_KEY, None)

    flash("Koneksi baru berhasil ditambahkan.", "success")

    return redirect(url_for("connection.connection_detail", id=connection.id))
