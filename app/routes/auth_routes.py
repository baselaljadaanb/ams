from flask import Blueprint, request

from app.controllers.auth_controller import (
    AdminLoginController,
    LeaderLoginController,
    LogoutController,
)
from app.middlewares.rate_limit_middleware import rate_limit

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "GET":
        return AdminLoginController.get()
    return rate_limit()(AdminLoginController.post)()


@auth_bp.route("/login/leader", methods=["GET", "POST"])
def leader_login():
    if request.method == "GET":
        return LeaderLoginController.get()
    return rate_limit()(LeaderLoginController.post)()


@auth_bp.route("/logout", methods=["POST"])
def logout():
    return LogoutController.post()
