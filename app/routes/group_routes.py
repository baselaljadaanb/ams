from flask import Blueprint
from app.controllers.group_controller import GroupController
from app.middlewares.role_middleware import admin_required

group_bp = Blueprint("groups", __name__, url_prefix="/groups")
ctrl = GroupController()


@group_bp.route("/")
@admin_required
def list_groups():
    return ctrl.list()


@group_bp.route("/create", methods=["GET", "POST"])
@admin_required
def create_group():
    from flask import request
    if request.method == "POST":
        return ctrl.create_post()
    return ctrl.create_get()


@group_bp.route("/<uuid:group_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_group(group_id):
    from flask import request
    if request.method == "POST":
        return ctrl.edit_post(group_id)
    return ctrl.edit_get(group_id)


@group_bp.route("/<uuid:group_id>/delete", methods=["POST"])
@admin_required
def delete_group(group_id):
    return ctrl.delete(group_id)
