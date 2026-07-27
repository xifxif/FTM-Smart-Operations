from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
)

from app.models.user import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    # Sudah login -> langsung ke Dashboard.
    if session.get("user_id"):
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":

        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):

            session["user_id"] = user.id
            session["username"] = user.username
            session["nama"] = user.nama
            session["role"] = user.role

            flash(f"Selamat datang, {user.nama}.", "success")

            next_url = request.args.get("next")

            return redirect(next_url or url_for("main.dashboard"))

        flash("Username atau password salah.", "danger")

    no_admin_yet = User.query.count() == 0

    return render_template("auth/login.html", no_admin_yet=no_admin_yet)


@auth_bp.route("/logout")
def logout():

    session.clear()

    flash("Anda berhasil logout.", "success")

    return redirect(url_for("auth.login"))
