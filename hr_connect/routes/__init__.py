"""Register all modular blueprints on the Flask application."""

from .attendance import attendance_bp
from .auth import auth_bp
from .communication import communication_bp
from .dashboard import dashboard_bp
from .employees import employees_bp
from .leave import leave_bp
from .notifications import notifications_bp
from .onboarding import onboarding_bp
from .performance import performance_bp
from .realtime import realtime_bp
from .recruitment import recruitment_bp
from .reports import reports_bp
from .settings import settings_bp


def register_blueprints(app):
    for bp in (
        auth_bp,
        dashboard_bp,
        employees_bp,
        recruitment_bp,
        onboarding_bp,
        attendance_bp,
        leave_bp,
        performance_bp,
        communication_bp,
        reports_bp,
        notifications_bp,
        settings_bp,
        realtime_bp,
    ):
        app.register_blueprint(bp)
