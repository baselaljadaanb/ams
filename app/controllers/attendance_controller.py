from __future__ import annotations

import uuid
from datetime import date

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.exceptions.business_exceptions import PastDateImmutableError, FutureDateNotAllowedError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.middlewares.role_middleware import admin_required, leader_required
from app.services.attendance_service import AttendanceService
from app.services.soldier_service import SoldierService
from app.services.group_service import GroupService
from app.utils.constants import ATTENDANCE_STATUSES


class AttendanceController:
    def __init__(self):
        self._service = AttendanceService()
        self._soldier_service = SoldierService()
        self._group_service = GroupService()

    @leader_required
    def record_get(self):
        group_id = current_user.group_id
        soldiers = self._service.list_group_soldiers_with_status(group_id)
        return render_template(
            "attendance/record.html",
            soldiers=soldiers,
            statuses=ATTENDANCE_STATUSES,
            today=True,
        )

    @leader_required
    def record_post(self):
        group_id = current_user.group_id
        soldier_ids = request.form.getlist("soldier_ids")
        statuses = request.form.getlist("statuses")
        justifications = request.form.getlist("justifications")

        if not soldier_ids:
            flash("No soldiers to record attendance for.", "warning")
            return redirect(url_for("attendance.record_attendance_get"))

        records_data = []
        for i, sid in enumerate(soldier_ids):
            status = statuses[i] if i < len(statuses) else None
            justification = justifications[i] if i < len(justifications) else None
            if status:
                records_data.append({
                    "soldier_id": uuid.UUID(sid),
                    "status": status,
                    "justification": justification or None,
                })

        try:
            self._service.record_bulk_attendance(
                records=records_data,
                date_recorded=date.today(),
                recorded_by=current_user.id,
                recorded_by_role="leader",
            )
            flash("Attendance recorded successfully.", "success")
        except (FieldValidationError, PastDateImmutableError, FutureDateNotAllowedError) as e:
            flash(str(e), "error")
        except EntityNotFoundError as e:
            flash(str(e), "error")

        return redirect(url_for("attendance.record_attendance_get"))

    @leader_required
    def history(self):
        group_id = current_user.group_id
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 25, type=int)
        date_from = request.args.get("date_from")
        date_to = request.args.get("date_to")
        status_filter = request.args.get("status")

        try:
            parsed_from = date.fromisoformat(date_from) if date_from else None
            parsed_to = date.fromisoformat(date_to) if date_to else None
        except ValueError:
            flash("Invalid date format provided.", "error")
            return redirect(url_for("attendance.record_attendance_get"))

        result = self._service.get_history(
            date_from=parsed_from,
            date_to=parsed_to,
            group_id=group_id,
            status_filter=status_filter,
            page=page,
            per_page=per_page,
        )
        pagination = self._make_pagination(result, date_from, date_to, status_filter)
        return render_template(
            "attendance/history.html",
            records=result["records"],
            pagination=pagination,
            statuses=ATTENDANCE_STATUSES,
            date_from=date_from or "",
            date_to=date_to or "",
            status_filter=status_filter or "",
        )

    @admin_required
    def admin_history(self):
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 25, type=int)
        date_from = request.args.get("date_from")
        date_to = request.args.get("date_to")
        group_id = request.args.get("group_id", type=uuid.UUID)
        status_filter = request.args.get("status")

        try:
            parsed_from = date.fromisoformat(date_from) if date_from else None
            parsed_to = date.fromisoformat(date_to) if date_to else None
        except ValueError:
            flash("Invalid date format provided.", "error")
            return redirect(url_for("attendance.record_attendance_get"))

        result = self._service.get_history(
            date_from=parsed_from,
            date_to=parsed_to,
            group_id=group_id,
            status_filter=status_filter,
            page=page,
            per_page=per_page,
        )
        groups = self._group_service.list_all()["groups"]
        pagination = self._make_pagination(result, date_from, date_to, status_filter, group_id=str(group_id) if group_id else None)

        return render_template(
            "attendance/admin_history.html",
            records=result["records"],
            pagination=pagination,
            statuses=ATTENDANCE_STATUSES,
            groups=groups,
            date_from=date_from or "",
            date_to=date_to or "",
            selected_group_id=str(group_id) if group_id else "",
            status_filter=status_filter or "",
        )

    @staticmethod
    def _make_pagination(result, date_from=None, date_to=None, status_filter=None, group_id=None):
        p = result
        page = p["page"]
        total_pages = p["pages"]
        per_page = p["per_page"]
        total = p["total"]

        pages_list = []
        for i in range(max(1, page - 2), min(total_pages, page + 2) + 1):
            pages_list.append(i)

        def build_url(pn):
            from urllib.parse import urlencode, parse_qs
            from flask import request as req
            params = parse_qs(req.query_string.decode())
            params["page"] = [str(pn)]
            return "?" + urlencode(params, doseq=True)

        return {
            "page": page,
            "total_pages": total_pages,
            "total": total,
            "per_page": per_page,
            "has_prev": page > 1,
            "prev_page": page - 1,
            "has_next": page < total_pages,
            "next_page": page + 1,
            "pages": pages_list,
        }
