from werkzeug.security import generate_password_hash, check_password_hash

from app import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)

    nama = db.Column(db.String(100), nullable=False)

    username = db.Column(db.String(50), unique=True, nullable=False)

    password = db.Column(db.String(255), nullable=False)

    role = db.Column(db.String(30), nullable=False)

    def set_password(self, raw_password):
        """Simpan password dalam bentuk hash (bukan plain text)."""
        self.password = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        """Cocokkan password yang diketik user saat login dengan hash
        yang tersimpan. Kompatibel juga kalau password lama (data
        seed/manual) masih berupa plain text."""

        if not self.password:
            return False

        try:
            if check_password_hash(self.password, raw_password):
                return True
        except ValueError:
            pass

        # Fallback: password lama disimpan apa adanya (belum di-hash).
        return self.password == raw_password