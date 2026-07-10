from __future__ import annotations

import uuid

from flask import flash, g, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user

from app.exceptions.validation_exceptions import FieldValidationError
from app.extensions.login_manager import (
    USER_PREFIX_ADMIN,
    USER_PREFIX_LEADER,
    make_admin_user,
    make_leader_user,
)
from app.services.admin_service import AdminService
from app.services.leader_service import LeaderService
from app.validators.leader_validators import validate_leader_name, validate_pin


class ProfileController:
    def __init__(self) -> None:
        self.admin_service = AdminService()
        self.leader_service = LeaderService()

    def _parse_user(self) -> tuple[str, uuid.UUID]:
        user_id = current_user.get_id()
        if user_id.startswith(USER_PREFIX_ADMIN):
            return "admin", uuid.UUID(user_id[len(USER_PREFIX_ADMIN):])
        if user_id.startswith(USER_PREFIX_LEADER):
            return "leader", uuid.UUID(user_id[len(USER_PREFIX_LEADER):])
        return "unknown", uuid.UUID(int=0)

    def view(self):
        role, real_id = self._parse_user()
        entity = None
        try:
            if role == "admin":
                entity = self.admin_service.get_by_id(real_id)
            elif role == "leader":
                entity = self.leader_service.get_by_id(real_id)
        except Exception:
            entity = None
        return render_template("profile/view.html", role=role, entity=entity)

    def edit_get(self):
        role, real_id = self._parse_user()
        entity = None
        try:
            if role == "admin":
                entity = self.admin_service.get_by_id(real_id)
            elif role == "leader":
                entity = self.leader_service.get_by_id(real_id)
        except Exception:
            entity = None
        return render_template("profile/edit.html", role=role, entity=entity)

    def edit_post(self):
        role, real_id = self._parse_user()
        full_name = request.form.get("full_name", "").strip()

        if not full_name:
            flash("Full name is required.", "error")
            entity = self._get_entity(role, real_id)
            return render_template("profile/edit.html", role=role, entity=entity), 400

        try:
            if role == "admin":
                self.admin_service.update_profile(real_id, full_name=full_name)
                admin = self.admin_service.get_by_id(real_id)
                if admin:
                    login_user(make_admin_user(admin))
            elif role == "leader":
                validate_leader_name(full_name)
                self.leader_service.update_profile(real_id, full_name=full_name)
                leader = self.leader_service.get_by_id(real_id)
                if leader:
                    login_user(make_leader_user(leader))
            session["full_name"] = full_name
            g.full_name = full_name
            flash("Profile updated successfully.", "success")
        except FieldValidationError as e:
            flash(str(e), "error")
            entity = self._get_entity(role, real_id)
            return render_template("profile/edit.html", role=role, entity=entity), 400

        return redirect(url_for("profile.view_profile"))

    def change_password_get(self):
        role, _ = self._parse_user()
        return render_template("profile/change_password.html", role=role)

    def change_password_post(self):
        role, real_id = self._parse_user()

        if role == "admin":
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")

            if new_pw != confirm_pw:
                flash("Passwords do not match.", "error")
                return render_template("profile/change_password.html", role=role), 400

            if len(new_pw) < 6:
                flash("Password must be at least 6 characters.", "error")
                return render_template("profile/change_password.html", role=role), 400

            try:
                if not self.admin_service.change_password(real_id, current_pw, new_pw):
                    flash("Current password is incorrect.", "error")
                    return render_template("profile/change_password.html", role=role), 400
                flash("Password changed successfully.", "success")
            except Exception:
                flash("An error occurred.", "error")
                return render_template("profile/change_password.html", role=role), 400

        elif role == "leader":
            new_pin = request.form.get("new_pin", "")
            confirm_pin = request.form.get("confirm_pin", "")

            if new_pin != confirm_pin:
                flash("PINs do not match.", "error")
                return render_template("profile/change_password.html", role=role), 400

            try:
                validate_pin(new_pin)
                self.leader_service.change_pin(real_id, new_pin)
                flash("PIN changed successfully.", "success")
            except (FieldValidationError, ValueError) as e:
                flash(str(e), "error")
                return render_template("profile/change_password.html", role=role), 400

        return redirect(url_for("profile.view_profile"))

    def _get_entity(self, role: str, real_id: uuid.UUID):
        try:
            if role == "admin":
                return self.admin_service.get_by_id(real_id)
            if role == "leader":
                return self.leader_service.get_by_id(real_id)
        except Exception:
            pass
        return None
