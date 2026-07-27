from datetime import datetime
from app import db


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(db.Integer)

    activity = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)