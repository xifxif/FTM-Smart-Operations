import os

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "ftm-smart-operations")

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://root:@localhost/ftm"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False