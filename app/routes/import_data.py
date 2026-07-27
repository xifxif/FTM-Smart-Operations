from flask import Blueprint, render_template, request
from werkzeug.utils import secure_filename

from app.services.import_service import import_excel
from app.utils.access import permission_required, CAN_MANAGE_ALL

import os

import_bp = Blueprint("import", __name__)

UPLOAD_FOLDER = "uploads"


@import_bp.route("/admin/import", methods=["GET", "POST"])
@permission_required(*CAN_MANAGE_ALL)
def import_page():

    if request.method == "POST":

        file = request.files["excel"]

        if file.filename == "":
            return "Tidak ada file."

        os.makedirs(
            UPLOAD_FOLDER,
            exist_ok=True
        )

        filename = secure_filename(
            file.filename
        )

        filepath = os.path.join(
            UPLOAD_FOLDER,
            filename
        )

        file.save(filepath)

        total = import_excel(filepath)

        return f"""
        Berhasil Import

        <br><br>

        Total Data :

        {total}
        """

    return render_template(
        "admin/import_excel.html"
    )