from flask import Blueprint
from app.controllers.attendance_controller import AttendanceController
from app.middlewares.role_middleware import leader_required, admin_required

attendance_bp = Blueprint("attendance", __name__, url_prefix="/attendance")
controller = AttendanceController()


@attendance_bp.route("/record", methods=["GET"])
@leader_required
def record_attendance_get():
    return controller.record_get()


@attendance_bp.route("/record", methods=["POST"])
@leader_required
def record_attendance_post():
    return controller.record_post()


@attendance_bp.route("/history")
@leader_required
def history():
    return controller.history()


@attendance_bp.route("/admin/history")
@admin_required
def admin_history():
    return controller.admin_history()
