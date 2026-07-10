from flask import Blueprint, render_template, redirect, url_for
from app.controllers.dashboard_controller import DashboardController
from app.middlewares.role_middleware import login_required_any

dashboard_bp = Blueprint("dashboard", __name__)
controller = DashboardController()


@dashboard_bp.route("/")
def root():
    return redirect(url_for("auth.admin_login"))


@dashboard_bp.route("/dashboard")
@login_required_any
def index():
    context = controller.index()
    return render_template("dashboard/index.html", **context)
