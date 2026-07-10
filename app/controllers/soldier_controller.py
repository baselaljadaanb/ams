from __future__ import annotations

import uuid

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.exceptions.business_exceptions import DuplicateMilitaryNumberError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.services.audit_service import AuditService
from app.services.group_service import GroupService
from app.services.soldier_service import SoldierService
from app.extensions.login_manager import USER_PREFIX_ADMIN
from app.utils.constants import AuditAction, AuditEntity


class SoldierController:
    def __init__(self) -> None:
        self.service = SoldierService()
        self.group_service = GroupService()

    @staticmethod
    def _admin_id():
        raw = current_user.id
        if raw.startswith(USER_PREFIX_ADMIN):
            return uuid.UUID(raw[len(USER_PREFIX_ADMIN):])
        return None

    def list(self):
        search = request.args.get("search", "").strip() or None
        group_id = request.args.get("group_id", "").strip()
        company = request.args.get("company", "").strip() or None
        battalion = request.args.get("battalion", "").strip() or None
        sort_by = request.args.get("sort_by", "full_name")
        sort_order = request.args.get("sort_order", "asc")
        page = request.args.get("page", 1, type=int)

        gid = uuid.UUID(group_id) if group_id else None

        result = self.service.list_all(
            search=search,
            group_id=gid,
            company=company,
            battalion=battalion,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
        )
        groups = self.group_service.list_all_basic()
        return render_template("soldiers/list.html", **result, groups=groups)

    def create_get(self):
        groups = self.group_service.list_all_basic()
        return render_template("soldiers/create.html", groups=groups)

    def create_post(self):
        military_number = request.form.get("military_number", "")
        full_name = request.form.get("full_name", "")
        battalion = request.form.get("battalion", "")
        company = request.form.get("company", "")
        group_id = request.form.get("group_id", "").strip()

        try:
            gid = uuid.UUID(group_id) if group_id else None
            if gid is None:
                raise FieldValidationError("group_id", "Group selection is required.")
            soldier = self.service.create_soldier(
                military_number=military_number,
                full_name=full_name,
                battalion=battalion,
                company=company,
                group_id=gid,
            )
            AuditService().log_action(
                action_type=AuditAction.ADDED.value,
                entity_type=AuditEntity.SOLDIER.value,
                entity_id=soldier.id,
                administrator_id=self._admin_id(),
                details={"full_name": soldier.full_name, "military_number": soldier.military_number},
                ip_address=request.remote_addr,
            )
            flash("Soldier created successfully.", "success")
            return redirect(url_for("soldiers.list_soldiers"))
        except (FieldValidationError, DuplicateMilitaryNumberError) as e:
            flash(e.user_message, "error")
            groups = self.group_service.list_all_basic()
            return render_template(
                "soldiers/create.html",
                groups=groups,
                military_number=military_number,
                full_name=full_name,
                battalion=battalion,
                company=company,
                group_id=group_id,
            ), 400

    def edit_get(self, soldier_id: uuid.UUID):
        try:
            soldier = self.service.get_by_id(soldier_id)
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("soldiers.list_soldiers"))

        groups = self.group_service.list_all_basic()
        return render_template("soldiers/edit.html", soldier=soldier, groups=groups)

    def edit_post(self, soldier_id: uuid.UUID):
        military_number = request.form.get("military_number", "").strip() or None
        full_name = request.form.get("full_name", "").strip() or None
        battalion = request.form.get("battalion", "").strip() or None
        company = request.form.get("company", "").strip() or None
        group_id = request.form.get("group_id", "").strip()

        try:
            gid = uuid.UUID(group_id) if group_id else None
            updated = self.service.update_soldier(
                soldier_id=soldier_id,
                military_number=military_number,
                full_name=full_name,
                battalion=battalion,
                company=company,
                group_id=gid,
            )
            AuditService().log_action(
                action_type=AuditAction.EDITED.value,
                entity_type=AuditEntity.SOLDIER.value,
                entity_id=soldier_id,
                administrator_id=self._admin_id(),
                details={"full_name": updated.full_name, "military_number": updated.military_number},
                ip_address=request.remote_addr,
            )
            flash("Soldier updated successfully.", "success")
            return redirect(url_for("soldiers.list_soldiers"))
        except (FieldValidationError, DuplicateMilitaryNumberError) as e:
            flash(e.user_message, "error")
            try:
                soldier = self.service.get_by_id(soldier_id)
            except EntityNotFoundError:
                return redirect(url_for("soldiers.list_soldiers"))
            groups = self.group_service.list_all_basic()
            return render_template(
                "soldiers/edit.html",
                soldier=soldier,
                groups=groups,
                edit_military_number=military_number,
                edit_full_name=full_name,
                edit_battalion=battalion,
                edit_company=company,
                edit_group_id=group_id,
            ), 400
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("soldiers.list_soldiers"))

    def transfer_get(self, soldier_id: uuid.UUID):
        try:
            soldier = self.service.get_by_id(soldier_id)
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("soldiers.list_soldiers"))

        groups = self.group_service.list_all_basic()
        return render_template("soldiers/transfer.html", soldier=soldier, groups=groups)

    def transfer_post(self, soldier_id: uuid.UUID):
        new_group_id = request.form.get("new_group_id", "").strip()

        try:
            gid = uuid.UUID(new_group_id) if new_group_id else None
            if gid is None:
                raise FieldValidationError("new_group_id", "Target group is required.")
            updated = self.service.transfer_soldier(soldier_id=soldier_id, new_group_id=gid)
            AuditService().log_action(
                action_type=AuditAction.GROUP_CHANGED.value,
                entity_type=AuditEntity.SOLDIER.value,
                entity_id=soldier_id,
                administrator_id=self._admin_id(),
                details={"full_name": updated.full_name, "new_group_id": str(new_group_id)},
                ip_address=request.remote_addr,
            )
            flash("Soldier transferred successfully.", "success")
            return redirect(url_for("soldiers.list_soldiers"))
        except (FieldValidationError, EntityNotFoundError) as e:
            flash(e.user_message, "error")
            return redirect(url_for("soldiers.transfer_soldier", soldier_id=soldier_id))

    def deactivate(self, soldier_id: uuid.UUID):
        try:
            soldier = self.service.get_by_id(soldier_id)
            self.service.deactivate_soldier(soldier_id)
            AuditService().log_action(
                action_type=AuditAction.DELETED.value,
                entity_type=AuditEntity.SOLDIER.value,
                entity_id=soldier_id,
                administrator_id=self._admin_id(),
                details={"full_name": soldier.full_name},
                ip_address=request.remote_addr,
            )
            flash("Soldier deactivated successfully.", "success")
        except (FieldValidationError, EntityNotFoundError) as e:
            flash(e.user_message, "error")

        return redirect(url_for("soldiers.list_soldiers"))
