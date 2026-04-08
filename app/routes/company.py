from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app import db
from app.models import Application, Company, PlacementDrive
from app.routes.auth import role_required

company_bp = Blueprint("company", __name__)


def current_company():
    return Company.query.filter_by(user_id=current_user.id).first_or_404()


@company_bp.route("/dashboard")
@role_required("company")
def dashboard():
    company = current_company()
    drives = PlacementDrive.query.filter_by(company_id=company.id).order_by(PlacementDrive.id.desc()).all()
    applicant_counts = {drive.id: Application.query.filter_by(drive_id=drive.id).count() for drive in drives}
    return render_template("company/dashboard.html", company=company, drives=drives, applicant_counts=applicant_counts)


@company_bp.route("/profile", methods=["GET", "POST"])
@role_required("company")
def profile():
    company = current_company()
    if request.method == "POST":
        company.company_name = request.form.get("company_name", "").strip()
        company.hr_contact = request.form.get("hr_contact", "").strip()
        company.website = request.form.get("website", "").strip()
        company.industry = request.form.get("industry", "").strip()
        db.session.commit()
        flash("Company profile updated.", "success")
        return redirect(url_for("company.profile"))
    return render_template("company/profile.html", company=company)


@company_bp.route("/drives/new", methods=["GET", "POST"])
@role_required("company")
def create_drive():
    company = current_company()
    if company.approval_status != "approved":
        flash("Company must be approved by admin before creating drives.", "danger")
        return redirect(url_for("company.dashboard"))

    if request.method == "POST":
        try:
            deadline = datetime.strptime(request.form.get("application_deadline", ""), "%Y-%m-%d").date()
        except ValueError:
            flash("Please provide a valid deadline date.", "danger")
            return render_template("company/drive_form.html", drive=None)

        drive = PlacementDrive(
            company_id=company.id,
            job_title=request.form.get("job_title", "").strip(),
            job_description=request.form.get("job_description", "").strip(),
            eligibility_criteria=request.form.get("eligibility_criteria", "").strip(),
            required_skills=request.form.get("required_skills", "").strip(),
            application_deadline=deadline,
            status="pending",
        )
        db.session.add(drive)
        db.session.commit()
        flash("Drive created and submitted for admin approval.", "success")
        return redirect(url_for("company.dashboard"))
    return render_template("company/drive_form.html", drive=None)


@company_bp.route("/drives/<int:drive_id>/edit", methods=["GET", "POST"])
@role_required("company")
def edit_drive(drive_id):
    company = current_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    if request.method == "POST":
        drive.job_title = request.form.get("job_title", "").strip()
        drive.job_description = request.form.get("job_description", "").strip()
        drive.eligibility_criteria = request.form.get("eligibility_criteria", "").strip()
        drive.required_skills = request.form.get("required_skills", "").strip()
        drive.application_deadline = datetime.strptime(request.form.get("application_deadline", ""), "%Y-%m-%d").date()
        if drive.status in {"rejected", "approved"}:
            drive.status = "pending"
        db.session.commit()
        flash("Drive updated.", "success")
        return redirect(url_for("company.dashboard"))
    return render_template("company/drive_form.html", drive=drive)


@company_bp.route("/drives/<int:drive_id>/delete", methods=["POST"])
@role_required("company")
def delete_drive(drive_id):
    company = current_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    db.session.delete(drive)
    db.session.commit()
    flash("Drive deleted.", "warning")
    return redirect(url_for("company.dashboard"))


@company_bp.route("/drives/<int:drive_id>/close", methods=["POST"])
@role_required("company")
def close_drive(drive_id):
    company = current_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    if drive.status == "approved":
        drive.status = "closed"
        db.session.commit()
        flash("Drive closed.", "info")
    else:
        flash("Only approved drives can be closed.", "warning")
    return redirect(url_for("company.dashboard"))


@company_bp.route("/drives/<int:drive_id>/applications")
@role_required("company")
def drive_applications(drive_id):
    company = current_company()
    drive = PlacementDrive.query.filter_by(id=drive_id, company_id=company.id).first_or_404()
    applications = Application.query.filter_by(drive_id=drive.id).order_by(Application.id.desc()).all()
    return render_template("company/applications.html", drive=drive, applications=applications)


@company_bp.route("/applications/<int:application_id>/status", methods=["POST"])
@role_required("company")
def update_application_status(application_id):
    status = request.form.get("status")
    if status not in {"shortlisted", "selected", "rejected"}:
        flash("Invalid status.", "danger")
        return redirect(request.referrer or url_for("company.dashboard"))

    company = current_company()
    application = Application.query.get_or_404(application_id)
    if application.drive.company_id != company.id:
        flash("Unauthorized action.", "danger")
        return redirect(url_for("company.dashboard"))

    application.status = status
    db.session.commit()
    flash("Application status updated.", "success")
    return redirect(request.referrer or url_for("company.dashboard"))
