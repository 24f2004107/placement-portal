import os
from uuid import uuid4

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user
from werkzeug.utils import secure_filename

from app import db
from app.models import Application, PlacementDrive, Student
from app.routes.auth import role_required

student_bp = Blueprint("student", __name__)
ALLOWED_EXTENSIONS = {"pdf"}


def current_student():
    return Student.query.filter_by(user_id=current_user.id).first_or_404()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@student_bp.route("/dashboard")
@role_required("student")
def dashboard():
    student = current_student()
    approved_drives = PlacementDrive.query.filter_by(status="approved").order_by(PlacementDrive.application_deadline.asc()).all()
    applications = Application.query.filter_by(student_id=student.id).order_by(Application.id.desc()).all()
    applied_drive_ids = {app.drive_id for app in applications}
    return render_template(
        "student/dashboard.html",
        student=student,
        approved_drives=approved_drives,
        applications=applications,
        applied_drive_ids=applied_drive_ids,
    )


@student_bp.route("/profile", methods=["GET", "POST"])
@role_required("student")
def profile():
    student = current_student()
    if request.method == "POST":
        student.branch = request.form.get("branch", "").strip()
        student.phone = request.form.get("phone", "").strip()
        student.skills = request.form.get("skills", "").strip()
        cgpa_raw = request.form.get("cgpa", "").strip()
        if cgpa_raw:
            try:
                student.cgpa = float(cgpa_raw)
            except ValueError:
                flash("CGPA must be a valid number.", "danger")
                return redirect(url_for("student.profile"))

        file = request.files.get("resume")
        if file and file.filename:
            if not allowed_file(file.filename):
                flash("Only PDF resume uploads are allowed.", "danger")
                return redirect(url_for("student.profile"))
            filename = secure_filename(file.filename)
            filename = f"{uuid4().hex}_{filename}"
            file.save(os.path.join(current_app.root_path, "static", "uploads", filename))
            student.resume_filename = filename

        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("student.profile"))
    return render_template("student/profile.html", student=student)


@student_bp.route("/drives/<int:drive_id>/apply", methods=["POST"])
@role_required("student")
def apply_drive(drive_id):
    student = current_student()
    drive = PlacementDrive.query.filter_by(id=drive_id, status="approved").first()
    if not drive:
        flash("Drive not available for application.", "danger")
        return redirect(url_for("student.dashboard"))

    exists = Application.query.filter_by(student_id=student.id, drive_id=drive_id).first()
    if exists:
        flash("You already applied to this drive.", "warning")
        return redirect(url_for("student.dashboard"))

    application = Application(student_id=student.id, drive_id=drive_id, status="applied")
    db.session.add(application)
    db.session.commit()
    flash("Application submitted.", "success")
    return redirect(url_for("student.dashboard"))
