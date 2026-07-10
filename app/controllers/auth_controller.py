from __future__ import annotations

from flask import flash, redirect, render_template, request, session, url_for
from flask_login import login_user, logout_user

from app.exceptions.auth_exceptions import (
    AccountLockedError,
    AuthenticationException,
    InvalidCredentialsError,
    SessionExpiredError,
)
from app.exceptions.validation_exceptions import FieldValidationError
from app.middlewares.rate_limit_middleware import rate_limit
from app.services.auth_service import AuthService
from app.validators.auth_validators import validate_leader_login


class AdminLoginController:
    @staticmethod
    def get():
        return render_template("auth/admin_login.html")

    @staticmethod
    def post():
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email:
            flash("Email is required.", "error")
            return render_template("auth/admin_login.html"), 400
        if not password:
            flash("Password is required.", "error")
            return render_template("auth/admin_login.html"), 400

        service = AuthService()
        ip = request.remote_addr
        user = service.authenticate_admin(email, password, ip_address=ip)

        if user is None:
            if service.is_admin_rate_limited(email):
                flash("Too many failed attempts. Please try again later.", "error")
                return render_template("auth/admin_login.html"), 429
            flash("Invalid email or password.", "error")
            return render_template("auth/admin_login.html"), 401

        login_user(user)
        session["role"] = "admin"
        session["full_name"] = user.full_name
        session.permanent = True

        flash("Welcome back!", "success")
        return redirect(url_for("dashboard.index"))

    @staticmethod
    def post_rate_limited():
        return render_template("auth/admin_login.html"), 429


class LeaderLoginController:
    @staticmethod
    def get():
        return render_template("auth/leader_login.html")

    @staticmethod
    def post():
        pin = request.form.get("pin", "").strip()

        try:
            validate_leader_login(pin)
        except FieldValidationError as e:
            flash(e.user_message, "error")
            return render_template("auth/leader_login.html"), 400

        service = AuthService()
        ip = request.remote_addr
        result = service.authenticate_leader(pin, ip_address=ip)

        if result is None:
            flash("Invalid PIN or account locked.", "error")
            return render_template("auth/leader_login.html"), 401

        login_user(result)
        session["role"] = "leader"
        session["full_name"] = result.full_name
        session["group_id"] = str(result.group_id)
        session.permanent = True

        flash("Welcome back!", "success")
        return redirect(url_for("dashboard.index"))


class LogoutController:
    @staticmethod
    def post():
        session.clear()
        logout_user()
        flash("You have been logged out.", "success")
        return redirect(url_for("auth.admin_login"))
