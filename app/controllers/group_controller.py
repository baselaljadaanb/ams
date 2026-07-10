from __future__ import annotations

import uuid

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.exceptions.business_exceptions import GroupNotEmptyError
from app.exceptions.not_found_exceptions import EntityNotFoundError
from app.exceptions.validation_exceptions import FieldValidationError
from app.extensions.login_manager import USER_PREFIX_ADMIN
from app.services.audit_service import AuditService
from app.services.group_service import GroupService
from app.utils.constants import AuditAction, AuditEntity


class GroupController:
    def __init__(self) -> None:
        self.service = GroupService()

    @staticmethod
    def _admin_id():
        raw = current_user.id
        if raw.startswith(USER_PREFIX_ADMIN):
            return uuid.UUID(raw[len(USER_PREFIX_ADMIN):])
        return None

    def list(self):
        search = request.args.get("search", "").strip() or None
        sort_by = request.args.get("sort_by", "name")
        sort_order = request.args.get("sort_order", "asc")
        page = request.args.get("page", 1, type=int)

        result = self.service.list_all(
            search=search,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
        )
        return render_template("groups/list.html", **result)

    def create_get(self):
        return render_template("groups/create.html")

    def create_post(self):
        name = request.form.get("name", "")
        description = request.form.get("description", "").strip() or None

        try:
            group = self.service.create_group(name=name, description=description)
            AuditService().log_action(
                action_type=AuditAction.ADDED.value,
                entity_type=AuditEntity.GROUP.value,
                entity_id=group.id,
                administrator_id=self._admin_id(),
                details={"name": group.name},
                ip_address=request.remote_addr,
            )
            flash("Group created successfully.", "success")
            return redirect(url_for("groups.list_groups"))
        except FieldValidationError as e:
            flash(e.user_message, "error")
            return render_template(
                "groups/create.html",
                name=name,
                description=description,
            ), 400

    def edit_get(self, group_id: uuid.UUID):
        try:
            group = self.service.get_by_id(group_id)
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("groups.list_groups"))

        return render_template("groups/edit.html", group=group)

    def edit_post(self, group_id: uuid.UUID):
        name = request.form.get("name", "")
        description = request.form.get("description", "").strip() or None

        try:
            updated = self.service.update_group(
                group_id=group_id,
                name=name,
                description=description,
            )
            AuditService().log_action(
                action_type=AuditAction.EDITED.value,
                entity_type=AuditEntity.GROUP.value,
                entity_id=group_id,
                administrator_id=self._admin_id(),
                details={"name": updated.name},
                ip_address=request.remote_addr,
            )
            flash("Group updated successfully.", "success")
            return redirect(url_for("groups.list_groups"))
        except FieldValidationError as e:
            flash(e.user_message, "error")
            try:
                group = self.service.get_by_id(group_id)
            except EntityNotFoundError:
                return redirect(url_for("groups.list_groups"))
            return render_template(
                "groups/edit.html",
                group=group,
                name=name,
                description=description,
            ), 400
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
            return redirect(url_for("groups.list_groups"))

    def delete(self, group_id: uuid.UUID):
        try:
            group = self.service.get_by_id(group_id)
            self.service.delete_group(group_id)
            AuditService().log_action(
                action_type=AuditAction.DELETED.value,
                entity_type=AuditEntity.GROUP.value,
                entity_id=group_id,
                administrator_id=self._admin_id(),
                details={"name": group.name},
                ip_address=request.remote_addr,
            )
            flash("Group deleted successfully.", "success")
        except EntityNotFoundError as e:
            flash(e.user_message, "error")
        except GroupNotEmptyError as e:
            flash(str(e), "error")

        return redirect(url_for("groups.list_groups"))
