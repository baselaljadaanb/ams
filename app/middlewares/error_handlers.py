from flask import render_template, current_app, request, redirect, flash, url_for

from app.exceptions.validation_exceptions import ValidationException
from app.exceptions.business_exceptions import BusinessException
from app.exceptions.not_found_exceptions import NotFoundException
from app.exceptions.auth_exceptions import AuthenticationException


def handle_400(error):
    return render_template("errors/400.html"), 400


def handle_401(error):
    return render_template("errors/401.html"), 401


def handle_403(error):
    return render_template("errors/403.html"), 403


def handle_404(error):
    return render_template("errors/404.html"), 404


def handle_429(error):
    return render_template("errors/429.html"), 429


def handle_500(error):
    current_app.logger.error(f"Unhandled exception: {error}")
    return render_template("errors/500.html"), 500


def handle_validation_exception(error: ValidationException):
    current_app.logger.warning(f"Validation error: {error.log_message}")
    return render_template("errors/400.html", message=error.user_message), 400


def handle_business_exception(error: BusinessException):
    current_app.logger.warning(f"Business rule violation: {error.log_message}")
    flash(error.user_message, "error")
    return redirect(request.referrer or url_for("dashboard.index"))


def handle_not_found_exception(error: NotFoundException):
    current_app.logger.warning(f"Resource not found: {error.log_message}")
    return render_template("errors/404.html", message=error.user_message), 404


def handle_auth_exception(error: AuthenticationException):
    current_app.logger.warning(f"Authentication error: {error.log_message}")
    return render_template("errors/401.html", message=error.user_message), 401
