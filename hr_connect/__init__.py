"""Flask application factory for HR Connect (Supabase PostgreSQL + SQLite)."""

import os
from flask import Flask, render_template
from flask_login import current_user
from sqlalchemy import inspect, text
from werkzeug.middleware.proxy_fix import ProxyFix

from config import Config
from .extensions import db, login_manager
from .models import Notification, User
from .routes import register_blueprints
from .seed import ensure_production_baseline, seed_database


def _ensure_user_columns():
    """Add newly introduced columns if running against an existing database file."""
    inspector = inspect(db.engine)
    if not inspector.has_table("users"):
        return
    cols = {c["name"] for c in inspector.get_columns("users")}
    statements = []
    if "must_change_password" not in cols:
        statements.append("ALTER TABLE users ADD COLUMN must_change_password BOOLEAN NOT NULL DEFAULT FALSE")
    if "provisioned_by" not in cols:
        statements.append("ALTER TABLE users ADD COLUMN provisioned_by VARCHAR(120) NOT NULL DEFAULT ''")
    if statements:
        with db.engine.begin() as conn:
            for stmt in statements:
                conn.execute(text(stmt))


def create_app(config_class=Config):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, "templates"),
        static_folder=os.path.join(base_dir, "static"),
    )
    app.config.from_object(config_class)

    # Respect Render reverse-proxy HTTPS headers
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    register_blueprints(app)

    @app.context_processor
    def inject_global_ui_state():
        base_ctx = {
            "is_postgres": bool(app.config.get("IS_POSTGRES", False)),
            "demo_mode": bool(app.config.get("DEMO_MODE", False)),
            "supabase_url": app.config.get("SUPABASE_URL", ""),
            "supabase_anon_key": app.config.get("SUPABASE_ANON_KEY", ""),
        }
        if current_user.is_authenticated:
            unread_notifs = (
                Notification.query.filter_by(user_id=current_user.id, is_read=False)
                .order_by(Notification.created_at.desc())
                .limit(5)
                .all()
            )
            unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
            base_ctx.update(
                {
                    "nav_unread_notifs": unread_notifs,
                    "nav_unread_count": unread_count,
                    "user_theme": current_user.theme_preference or "system",
                }
            )
            return base_ctx
        base_ctx.update({"nav_unread_notifs": [], "nav_unread_count": 0, "user_theme": "light"})
        return base_ctx

    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    with app.app_context():
        try:
            db.create_all()
            _ensure_user_columns()
            if not app.config.get("TESTING"):
                if app.config.get("SEED_DEMO_DATA"):
                    seed_database(force=False)
                else:
                    ensure_production_baseline(
                        admin_email=app.config["ADMIN_BOOTSTRAP_EMAIL"],
                        admin_password=app.config["ADMIN_BOOTSTRAP_PASSWORD"],
                        admin_name=app.config["ADMIN_BOOTSTRAP_NAME"],
                    )
        except Exception as exc:
            db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
            if ".supabase.co:" in db_uri and "pooler.supabase.com" not in db_uri:
                app.logger.error(
                    "Supabase Direct host (db.<ref>.supabase.co) uses IPv6 and is unreachable from Render. "
                    "Use the Supabase Session/Transaction Pooler URI (*.pooler.supabase.com) in DATABASE_URL."
                )
            app.logger.error("Database initialization failed: %s", exc)
            raise

    return app
