from flask import Blueprint, render_template

from app.controllers.audit_controller import AuditController
from app.middlewares.role_middleware import admin_required

audit_bp = Blueprint("audit", __name__, url_prefix="/audit")


@audit_bp.route("/")
@admin_required
def list_audit_logs():
    controller = AuditController()
    context = controller.list_logs()
    return render_template("audit/index.html", **context)
