from flask import Blueprint
from app.controllers.leader_controller import LeaderController
from app.middlewares.role_middleware import admin_required

leader_bp = Blueprint("leaders", __name__, url_prefix="/leaders")
ctrl = LeaderController()


@leader_bp.route("/")
@admin_required
def list_leaders():
    return ctrl.list()


@leader_bp.route("/create", methods=["GET", "POST"])
@admin_required
def create_leader():
    from flask import request
    if request.method == "POST":
        return ctrl.create_post()
    return ctrl.create_get()


@leader_bp.route("/<uuid:leader_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_leader(leader_id):
    from flask import request
    if request.method == "POST":
        return ctrl.edit_post(leader_id)
    return ctrl.edit_get(leader_id)


@leader_bp.route("/<uuid:leader_id>/change-pin", methods=["GET", "POST"])
@admin_required
def change_pin(leader_id):
    from flask import request
    if request.method == "POST":
        return ctrl.change_pin_post(leader_id)
    return ctrl.change_pin_get(leader_id)


@leader_bp.route("/<uuid:leader_id>/deactivate", methods=["POST"])
@admin_required
def deactivate_leader(leader_id):
    return ctrl.deactivate(leader_id)
