from flask import Blueprint, request
from app.controllers.profile_controller import ProfileController
from app.middlewares.role_middleware import login_required_any

profile_bp = Blueprint("profile", __name__, url_prefix="/profile")
ctrl = ProfileController()


@profile_bp.route("/")
@login_required_any
def view_profile():
    return ctrl.view()


@profile_bp.route("/edit", methods=["GET", "POST"])
@login_required_any
def edit_profile():
    if request.method == "POST":
        return ctrl.edit_post()
    return ctrl.edit_get()


@profile_bp.route("/change-password", methods=["GET", "POST"])
@login_required_any
def change_password():
    if request.method == "POST":
        return ctrl.change_password_post()
    return ctrl.change_password_get()
