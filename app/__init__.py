from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

db = SQLAlchemy()
migrate = Migrate()


def create_app():
    app = Flask(__name__)

    app.config.from_object("config.Config")

    db.init_app(app)
    migrate.init_app(app, db)

    # Import Model
    from app.models import User, Connection, ActivityLog, Sto

    # Register Blueprint
    from app.routes.auth import auth_bp
    app.register_blueprint(auth_bp)

    from app.routes.main import main
    app.register_blueprint(main)

    from app.routes.ea import ea_bp
    app.register_blueprint(ea_bp)

    from app.routes.oa import oa_bp
    app.register_blueprint(oa_bp)

    from app.routes.odc import odc_bp
    app.register_blueprint(odc_bp)

    from app.routes.gpon import gpon_bp
    app.register_blueprint(gpon_bp)

    from app.routes.search import search_bp
    app.register_blueprint(search_bp)
    
    from app.routes.import_data import import_bp
    app.register_blueprint(import_bp)

    from app.routes.connection import connection_bp
    app.register_blueprint(connection_bp)

    from app.routes.connection_action import action_bp
    app.register_blueprint(action_bp)

    from app.routes.sto import sto_bp
    app.register_blueprint(sto_bp)

    _register_auth_guard(app)
    _register_cli(app)
    _seed_default_users(app)

    return app


def _seed_default_users(app):
    """Pastikan 3 akun tetap (admin, operator, helpdesk) selalu ada,
    di server manapun aplikasi dijalankan — tanpa perlu daftar/CLI
    manual lagi. Dijalankan otomatis setiap kali aplikasi start.

    Kalau username sudah ada, passwordnya disamakan lagi ke nilai
    tetap di bawah supaya akunnya benar-benar "paten".
    """

    from app.models.user import User

    DEFAULT_USERS = [
        {"username": "admin", "password": "admin123", "nama": "Admin", "role": "admin"},
        {"username": "operator", "password": "operator:321", "nama": "Operator", "role": "operator"},
        {"username": "helpdesk", "password": "bantuan", "nama": "Helpdesk", "role": "helpdesk"},
    ]

    with app.app_context():
        try:
            db.create_all()

            for data in DEFAULT_USERS:
                user = User.query.filter_by(username=data["username"]).first()

                if user is None:
                    user = User(
                        nama=data["nama"],
                        username=data["username"],
                        role=data["role"],
                        password="",
                    )
                    db.session.add(user)

                user.nama = data["nama"]
                user.role = data["role"]
                user.set_password(data["password"])

            db.session.commit()
        except Exception as exc:
            # Jangan sampai aplikasi gagal start hanya gara-gara seeding
            # akun gagal (misal DB belum siap saat start pertama kali).
            db.session.rollback()
            app.logger.warning(f"Gagal seed akun default: {exc}")


def _register_auth_guard(app):
    """Wajibkan login sebelum mengakses aplikasi. Halaman login itu
    sendiri, endpoint logout, dan file static tetap boleh diakses tanpa
    login."""

    from flask import session, redirect, url_for, request

    PUBLIC_ENDPOINTS = {"auth.login", "auth.logout", "static"}

    @app.before_request
    def require_login():

        if request.endpoint in PUBLIC_ENDPOINTS or request.endpoint is None:
            return None

        if not session.get("user_id"):
            return redirect(url_for("auth.login", next=request.path))

        return None


def _register_cli(app):
    """Perintah CLI `flask create-admin` untuk membuat akun admin
    pertama kali (tabel `users` masih kosong setelah migrasi)."""

    import click

    @app.cli.command("create-admin")
    @click.argument("username")
    @click.argument("password")
    @click.option("--nama", default=None, help="Nama lengkap admin.")
    @click.option("--role", default="admin", help="Role user (default: admin).")
    def create_admin(username, password, nama, role):
        from app.models.user import User

        if User.query.filter_by(username=username).first():
            click.echo(f"Username '{username}' sudah dipakai.")
            return

        user = User(
            nama=nama or username.title(),
            username=username,
            role=role,
            password="",
        )
        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        click.echo(f"Admin '{username}' berhasil dibuat.")