from __future__ import annotations

import uuid

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.exceptions.business_exceptions import GroupAlreadyHasLeaderError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.services.audit_service import AuditService
from app.services.group_service import GroupService
from app.services.leader_service import LeaderService
from app.extensions.login_manager import USER_PREFIX_ADMIN
from app.utils.constants import AuditAction, AuditEntity


class LeaderController:
    def __init__(self) -> None:
        self.service = LeaderService()
        self.group_service = GroupService()

    @staticmethod
    def _admin_id():
        raw = current_user.id
        if raw.startswith(USER_PREFIX_ADMIN):
            return uuid.UUID(raw[len(USER_PREFIX_ADMIN):])
        return None

    def list(self):
        search = request.args.get("search", "").strip() or None
        sort_by = request.args.get("sort_by", "full_name")
        sort_order = request.args.get("sort_order", "asc")
        page = request.args.get("page", 1, type=int)
        include_inactive = request.args.get("include_inactive", "").strip() == "1"

        result = self.service.list_all(
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            include_inactive=include_inactive,
        )
        return render_template("leaders/list.html", **result, include_inactive=include_inactive)

    def create_get(self):
        groups = self.group_service.list_available_for_leader()
        return render_template("leaders/create.html", groups=groups)

    def create_post(self):
        full_name = request.form.get("full_name", "")
        pin = request.form.get("pin", "")
        group_id = request.form.get("group_id", "").strip()

        try:
            gid = uuid.UUID(group_id) if group_id else None
            if gid is None:
                raise FieldValidationError("group_id", "Group selection is required.")
            leader = self.service.create_leader(full_name=full_name, pin=pin, group_id=gid)
            AuditService().log_action(
                action_type=AuditAction.ADDED.value,
                entity_type=AuditEntity.LEADER.value,
                entity_id=leader.id,
                administrator_id=self._admin_id(),
                details={"full_name": leader.full_name},
                ip_address=request.remote_addr,
            )
            flash("Leader created successfully.", "success")
            return redirect(url_for("leaders.list_leaders"))
        except (FieldValidationError, GroupAlreadyHasLeaderError) as e:
            flash(e.user_message, "error")
            groups = self.group_service.list_available_for_leader()
            return render_template(
                "leaders/create.html",
                groups=groups,
                full_name=full_name,
                group_id=group_id,
            ), 400

    def edit_get(self, leader_id: uuid.UUID):
        try:
            leader = self.service.get_by_id(leader_id)
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("leaders.list_leaders"))

        groups = self.group_service.list_all_basic()
        return render_template("leaders/edit.html", leader=leader, groups=groups)

    def edit_post(self, leader_id: uuid.UUID):
        full_name = request.form.get("full_name", "").strip() or None
        group_id = request.form.get("group_id", "").strip()

        try:
            gid = uuid.UUID(group_id) if group_id else None
            updated = self.service.update_leader(
                leader_id=leader_id,
                full_name=full_name,
                group_id=gid,
            )
            AuditService().log_action(
                action_type=AuditAction.EDITED.value,
                entity_type=AuditEntity.LEADER.value,
                entity_id=leader_id,
                administrator_id=self._admin_id(),
                details={"full_name": updated.full_name},
                ip_address=request.remote_addr,
            )
            flash("Leader updated successfully.", "success")
            return redirect(url_for("leaders.list_leaders"))
        except (FieldValidationError, GroupAlreadyHasLeaderError) as e:
            flash(e.user_message, "error")
            try:
                leader = self.service.get_by_id(leader_id)
            except EntityNotFoundError:
                return redirect(url_for("leaders.list_leaders"))
            groups = self.group_service.list_all_basic()
            return render_template(
                "leaders/edit.html",
                leader=leader,
                groups=groups,
                edit_full_name=full_name,
                edit_group_id=str(gid) if gid else None,
            ), 400
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("leaders.list_leaders"))

    def change_pin_get(self, leader_id: uuid.UUID):
        try:
            leader = self.service.get_by_id(leader_id)
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("leaders.list_leaders"))

        return render_template("leaders/change_pin.html", leader=leader)

    def change_pin_post(self, leader_id: uuid.UUID):
        new_pin = request.form.get("new_pin", "")
        confirm_pin = request.form.get("confirm_pin", "")

        if new_pin != confirm_pin:
            flash("PINs do not match.", "error")
            return self._change_pin_error(leader_id)

        try:
            self.service.change_pin(leader_id=leader_id, new_pin=new_pin)
            AuditService().log_action(
                action_type=AuditAction.PIN_CHANGED.value,
                entity_type=AuditEntity.LEADER.value,
                entity_id=leader_id,
                administrator_id=self._admin_id(),
                details={},
                ip_address=request.remote_addr,
            )
            flash("PIN changed successfully.", "success")
            return redirect(url_for("leaders.list_leaders"))
        except FieldValidationError as e:
            flash(e.user_message, "error")
            return self._change_pin_error(leader_id)
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("leaders.list_leaders"))

    def _change_pin_error(self, leader_id: uuid.UUID):
        try:
            leader = self.service.get_by_id(leader_id)
        except EntityNotFoundError:
            return redirect(url_for("leaders.list_leaders"))
        return render_template("leaders/change_pin.html", leader=leader), 400

    def deactivate(self, leader_id: uuid.UUID):
        try:
            leader = self.service.get_by_id(leader_id)
            self.service.deactivate(leader_id)
            AuditService().log_action(
                action_type=AuditAction.DELETED.value,
                entity_type=AuditEntity.LEADER.value,
                entity_id=leader_id,
                administrator_id=self._admin_id(),
                details={"full_name": leader.full_name},
                ip_address=request.remote_addr,
            )
            flash("Leader deactivated successfully.", "success")
        except FieldValidationError as e:
            flash(e.user_message, "error")
        except EntityNotFoundError as e:
            flash(e.user_message, "error")

        return redirect(url_for("leaders.list_leaders"))
