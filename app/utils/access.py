from functools import wraps

from flask import session, redirect, url_for, flash, request

# =====================================
# Definisi hak akses per role
# =====================================
#
# admin     : akses penuh (kelola koneksi, kelola STO, import data, hapus data)
# operator  : boleh tambah/edit koneksi & port, TIDAK boleh hapus, import,
#             atau kelola STO
# helpdesk  : hanya boleh melihat (dashboard, cari, detail koneksi),
#             tidak bisa mengubah apapun

ROLE_ADMIN = "admin"
ROLE_OPERATOR = "operator"
ROLE_HELPDESK = "helpdesk"

# Role yang boleh menambah/mengedit koneksi & port.
CAN_EDIT_CONNECTION = (ROLE_ADMIN, ROLE_OPERATOR)

# Role yang boleh menghapus data, import Excel, dan kelola STO.
CAN_MANAGE_ALL = (ROLE_ADMIN,)


def current_role():
    return session.get("role")


def permission_required(*roles):
    """Decorator: hanya izinkan role yang disebutkan mengakses route ini.
    Kalau role user yang sedang login tidak termasuk salah satu `roles`,
    request ditolak (flash pesan + redirect ke Dashboard)."""

    def decorator(view_func):
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            if current_role() not in roles:
                flash("Anda tidak memiliki akses untuk melakukan aksi ini.", "danger")
                return redirect(url_for("main.dashboard"))
            return view_func(*args, **kwargs)

        return wrapped_view

    return decorator


def view_only_mode(requested_mode):
    """Dipakai di route halaman panel (GPON/EA/OA/ODC) yang punya query
    param `mode` (view/add/edit_xxx). Kalau role yang sedang login
    adalah helpdesk, paksa mode selalu 'view' — supaya helpdesk tidak
    bisa membuka mode tambah/edit port sama sekali, walau mencoba lewat
    URL langsung sekalipun."""

    if current_role() == ROLE_HELPDESK:
        return "view"

    return requested_mode
