from flask_wtf.csrf import CSRFError
from flask import render_template, current_app


def init_csrf_error_handler(app):
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        current_app.logger.warning(f"CSRF token validation failed: {error.description}")
        return render_template("errors/400.html", message="Form expired. Please try again."), 400
