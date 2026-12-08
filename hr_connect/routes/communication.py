"""Internal HR Communication Centre, announcements, and Benefits & Policies hub."""

from datetime import date
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Announcement, AnnouncementRead, Benefit, Notification, User
from ..permissions import announcement_visible_to_user, record_audit, roles_required

communication_bp = Blueprint("communication", __name__)


@communication_bp.route("/communication")
@login_required
def index():
    q = (request.args.get("q") or "").strip()
    category = (request.args.get("category") or "").strip()
    view = request.args.get("view") or "active"

    query = Announcement.query
    if view == "archived":
        query = query.filter_by(is_archived=True)
    else:
        query = query.filter_by(is_archived=False)

    if category:
        query = query.filter_by(category=category)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            (Announcement.title.ilike(like_q)) | (Announcement.description.ilike(like_q))
        )

    all_matching = query.order_by(Announcement.published_at.desc()).all()
    announcements = [a for a in all_matching if announcement_visible_to_user(a, current_user)]
    read_ids = {r.announcement_id for r in AnnouncementRead.query.filter_by(user_id=current_user.id).all()}

    categories = ["Company", "HR Notice", "Policy Update", "Holiday", "Event", "Reminder", "Training"]
    audiences = ["All Staff", "Managers", "HR & Recruiters", "Engineering", "Product & Design", "Customer Success"]

    return render_template(
        "communication/index.html",
        announcements=announcements,
        read_ids=read_ids,
        q=q,
        category=category,
        view=view,
        categories=categories,
        audiences=audiences,
    )


@communication_bp.route("/communication/<int:ann_id>")
@login_required
def detail(ann_id: int):
    ann = Announcement.query.get_or_404(ann_id)
    if not announcement_visible_to_user(ann, current_user):
        abort(403)

    existing_read = AnnouncementRead.query.filter_by(
        announcement_id=ann.id, user_id=current_user.id
    ).first()
    if not existing_read:
        db.session.add(AnnouncementRead(announcement_id=ann.id, user_id=current_user.id))
        db.session.commit()

    return render_template("communication/detail.html", announcement=ann)


@communication_bp.route("/communication/create", methods=["POST"])
@login_required
@roles_required("hr_manager")
def create():
    title = (request.form.get("title") or "").strip()
    category = (request.form.get("category") or "Company").strip()
    description = (request.form.get("description") or "").strip()
    target_audience = (request.form.get("target_audience") or "All Staff").strip()
    priority = (request.form.get("priority") or "Normal").strip()
    expiry_str = request.form.get("expiry_date") or ""

    if not title or not description:
        flash("Announcement title and description are required.", "danger")
        return redirect(url_for("communication.index"))

    expiry_date = date.fromisoformat(expiry_str) if expiry_str else None
    ann = Announcement(
        title=title,
        category=category,
        description=description,
        author_name=current_user.full_name,
        target_audience=target_audience,
        priority=priority,
        expiry_date=expiry_date,
    )
    db.session.add(ann)
    db.session.flush()

    # Deliver notification to matching audience
    for user in User.query.all():
        if user.id != current_user.id and announcement_visible_to_user(ann, user):
            db.session.add(
                Notification(
                    user_id=user.id,
                    category="Announcement",
                    title=f"{priority} Notice: {title}",
                    event_description=f"Published by {current_user.full_name} ({category}).",
                    required_action="Read announcement details in Communication Centre",
                    responsible_user=user.full_name,
                    deadline_label=expiry_date.strftime("%d %b %Y") if expiry_date else "Open Notice",
                    action_url=f"/communication/{ann.id}",
                )
            )

    record_audit(current_user, "Published Announcement", f"Announcement:{ann.id}", f"{title} -> {target_audience}")
    db.session.commit()
    flash(f"Announcement '{title}' published to {target_audience}.", "success")
    return redirect(url_for("communication.index"))


@communication_bp.route("/communication/<int:ann_id>/edit", methods=["POST"])
@login_required
@roles_required("hr_manager")
def edit(ann_id: int):
    ann = Announcement.query.get_or_404(ann_id)
    ann.title = (request.form.get("title") or ann.title).strip()
    ann.category = (request.form.get("category") or ann.category).strip()
    ann.description = (request.form.get("description") or ann.description).strip()
    ann.target_audience = (request.form.get("target_audience") or ann.target_audience).strip()
    ann.priority = (request.form.get("priority") or ann.priority).strip()
    expiry_str = request.form.get("expiry_date") or ""
    if expiry_str:
        ann.expiry_date = date.fromisoformat(expiry_str)

    record_audit(current_user, "Edited Announcement", f"Announcement:{ann.id}", ann.title)
    db.session.commit()
    flash("Announcement updated.", "success")
    return redirect(url_for("communication.detail", ann_id=ann.id))


@communication_bp.route("/communication/<int:ann_id>/archive", methods=["POST"])
@login_required
@roles_required("hr_manager")
def toggle_archive(ann_id: int):
    ann = Announcement.query.get_or_404(ann_id)
    ann.is_archived = not ann.is_archived
    record_audit(
        current_user,
        "Archived Announcement" if ann.is_archived else "Restored Announcement",
        f"Announcement:{ann.id}",
        ann.title,
    )
    db.session.commit()
    flash(f"Announcement {'archived' if ann.is_archived else 'restored to active notices'}.", "info")
    return redirect(url_for("communication.index"))


@communication_bp.route("/benefits")
@login_required
def benefits():
    cat = (request.args.get("category") or "").strip()
    query = Benefit.query
    if cat:
        query = query.filter_by(category=cat)
    benefits_list = query.order_by(Benefit.category.asc()).all()
    return render_template("communication/benefits.html", benefits=benefits_list, selected_cat=cat)
