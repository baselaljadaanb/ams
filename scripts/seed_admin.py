from __future__ import annotations

import click
from flask.cli import with_appcontext

from app.extensions.database import db
from app.services.admin_service import AdminService


@click.command("seed-admin")
@click.option("--email", default="admin@ams.local", help="Admin email")
@click.option("--password", default="admin123", help="Admin password")
@click.option("--name", default="System Administrator", help="Admin full name")
@with_appcontext
def seed_admin_command(email: str, password: str, name: str) -> None:
    from app.models.administrator import Administrator

    existing = db.session.query(Administrator).filter(Administrator.email == email).first()
    if existing:
        click.echo(f"Admin '{email}' already exists. Skipping.")
        return

    AdminService().create_admin(email=email, password=password, full_name=name)
    click.echo(f"Admin '{email}' created successfully.")
