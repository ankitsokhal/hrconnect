"""Real-time multi-user sync (SSE + Pulse) and Render healthcheck endpoints."""

import json
import time
from flask import Blueprint, Response, current_app, jsonify, stream_with_context
from flask_login import current_user, login_required
from sqlalchemy import text

from ..extensions import db
from ..models import Announcement, AuditLog, LeaveRequest, Notification

realtime_bp = Blueprint("realtime", __name__)


def _build_live_snapshot(user) -> dict:
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    latest_notif = (
        Notification.query.filter_by(user_id=user.id, is_read=False)
        .order_by(Notification.id.desc())
        .first()
    )

    pending_approvals = 0
    if user.role_slug == "hr_manager":
        pending_approvals = LeaveRequest.query.filter_by(status="Pending").count()
    elif user.role_slug == "line_manager" and user.employee:
        team_ids = [m.id for m in user.employee.direct_reports]
        if team_ids:
            pending_approvals = LeaveRequest.query.filter(
                LeaveRequest.employee_id.in_(team_ids),
                LeaveRequest.status == "Pending",
            ).count()

    latest_ann = Announcement.query.filter_by(is_archived=False).order_by(Announcement.id.desc()).first()
    latest_audit = AuditLog.query.order_by(AuditLog.id.desc()).first()

    return {
        "unread_notifications": unread_count,
        "latest_notification": (
            {
                "id": latest_notif.id,
                "title": latest_notif.title,
                "category": latest_notif.category,
                "action_url": latest_notif.action_url,
            }
            if latest_notif
            else None
        ),
        "pending_approvals": pending_approvals,
        "latest_announcement_id": latest_ann.id if latest_ann else 0,
        "latest_audit_id": latest_audit.id if latest_audit else 0,
    }


@realtime_bp.route("/healthz")
def healthz():
    """Render health check verifying database connectivity."""
    try:
        db.session.execute(text("SELECT 1"))
        db_type = "postgresql" if current_app.config.get("IS_POSTGRES") else "sqlite"
        return jsonify({"status": "ok", "database": db_type}), 200
    except Exception as exc:
        return jsonify({"status": "error", "detail": str(exc)}), 500


@realtime_bp.route("/api/live/pulse")
@login_required
def live_pulse():
    """Lightweight live snapshot for real-time UI sync."""
    return jsonify(_build_live_snapshot(current_user))


@realtime_bp.route("/api/live/stream")
@login_required
def live_stream():
    """Server-Sent Events stream pushing live database updates to active users."""
    user_id = current_user.id

    @stream_with_context
    def event_stream():
        last_sig = None
        # Keep each SSE connection open for ~25s so Gunicorn threads stay healthy;
        # browser EventSource automatically reconnects seamlessly.
        for _ in range(10):
            db.session.expire_all()
            from ..models import User

            user = db.session.get(User, user_id)
            if not user:
                break
            snap = _build_live_snapshot(user)
            sig = (
                snap["unread_notifications"],
                snap["pending_approvals"],
                snap["latest_announcement_id"],
                snap["latest_audit_id"],
            )
            if sig != last_sig:
                last_sig = sig
                yield f"event: pulse\ndata: {json.dumps(snap)}\n\n"
            else:
                yield ": keepalive\n\n"
            time.sleep(2.5)

    return Response(
        event_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
