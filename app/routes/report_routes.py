from __future__ import annotations

from datetime import date

from flask import Blueprint, render_template, request

from app.controllers.report_controller import ReportController
from app.middlewares.role_middleware import admin_required, login_required_any

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")
controller = ReportController()


@reports_bp.route("/daily")
@login_required_any
def daily_report():
    date_str = request.args.get("date")
    group_id = request.args.get("group_id")

    report_date = None
    if date_str:
        try:
            report_date = date.fromisoformat(date_str)
        except (ValueError, TypeError):
            report_date = None

    context = controller.daily(report_date=report_date, group_id=group_id)
    return render_template("reports/daily.html", **context)


@reports_bp.route("/historical")
@login_required_any
def historical_report():
    date_from_str = request.args.get("date_from")
    date_to_str = request.args.get("date_to")
    group_id = request.args.get("group_id")
    status_filter = request.args.get("status")
    search = request.args.get("search")
    page_str = request.args.get("page")

    date_from = None
    date_to = None
    page = 1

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

    if page_str:
        try:
            page = max(1, int(page_str))
        except (ValueError, TypeError):
            page = 1

    context = controller.historical(
        date_from=date_from,
        date_to=date_to,
        group_id=group_id,
        status_filter=status_filter,
        search=search,
        page=page,
    )
    return render_template("reports/historical.html", **context)


@reports_bp.route("/groups")
@admin_required
def group_report():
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

    context = controller.groups(date_from=date_from, date_to=date_to, group_id=group_id)
    return render_template("reports/groups.html", **context)


@reports_bp.route("/soldiers")
@admin_required
def soldier_report():
    search = request.args.get("search")
    group_id = request.args.get("group_id")
    page_str = request.args.get("page")

    page = 1
    if page_str:
        try:
            page = max(1, int(page_str))
        except (ValueError, TypeError):
            page = 1

    context = controller.soldiers(search=search, group_id=group_id, page=page)
    return render_template("reports/soldiers.html", **context)
