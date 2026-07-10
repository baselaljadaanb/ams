from flask import Blueprint
from app.controllers.soldier_controller import SoldierController
from app.middlewares.role_middleware import admin_required

soldier_bp = Blueprint("soldiers", __name__, url_prefix="/soldiers")
ctrl = SoldierController()


@soldier_bp.route("/")
@admin_required
def list_soldiers():
    return ctrl.list()


@soldier_bp.route("/create", methods=["GET", "POST"])
@admin_required
def create_soldier():
    from flask import request
    if request.method == "POST":
        return ctrl.create_post()
    return ctrl.create_get()


@soldier_bp.route("/<uuid:soldier_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_soldier(soldier_id):
    from flask import request
    if request.method == "POST":
        return ctrl.edit_post(soldier_id)
    return ctrl.edit_get(soldier_id)


@soldier_bp.route("/<uuid:soldier_id>/transfer", methods=["GET", "POST"])
@admin_required
def transfer_soldier(soldier_id):
    from flask import request
    if request.method == "POST":
        return ctrl.transfer_post(soldier_id)
    return ctrl.transfer_get(soldier_id)


@soldier_bp.route("/<uuid:soldier_id>/deactivate", methods=["POST"])
@admin_required
def deactivate_soldier(soldier_id):
    return ctrl.deactivate(soldier_id)
