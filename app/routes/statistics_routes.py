from __future__ import annotations

from datetime import date

from flask import Blueprint, render_template, request

from app.controllers.statistics_controller import StatisticsController
from app.middlewares.role_middleware import login_required_any

statistics_bp = Blueprint("statistics", __name__, url_prefix="/statistics")
controller = StatisticsController()


@statistics_bp.route("/")
@login_required_any
def index():
    date_from_str = request.args.get("date_from")
    date_to_str = request.args.get("date_to")
    group_id = request.args.get("group_id")

    date_from = None
    date_to = None

    if date_from_str:
        try:
            date_from = date.fromisoformat(date_from_str)
        except (ValueError, TypeError):
            date_from = None

    if date_to_str:
        try:
            date_to = date.fromisoformat(date_to_str)
        except (ValueError, TypeError):
            date_to = None

    context = controller.index(date_from=date_from, date_to=date_to, group_id=group_id)
    return render_template("statistics/index.html", **context)
