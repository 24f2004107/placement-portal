from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_

from app import db
from app.models import Application, Company, PlacementDrive, Student, User
from app.routes.auth import role_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    stats = {
        "students": Student.query.count(),
        "companies": Company.query.count(),
        "drives": PlacementDrive.query.count(),
        "applications": Application.query.count(),
    }
    pending_companies = Company.query.filter_by(approval_status="pending").all()
    pending_drives = PlacementDrive.query.filter_by(status="pending").all()
    return render_template("admin/dashboard.html", stats=stats, pending_companies=pending_companies, pending_drives=pending_drives)


@admin_bp.route("/students")
@role_required("admin")
def students():
    q = request.args.get("q", "").strip()
    query = Student.query.join(User)
    if q:
        query = query.filter(or_(User.name.ilike(f"%{q}%"), User.email.ilike(f"%{q}%"), Student.phone.ilike(f"%{q}%"), Student.id == q if q.isdigit() else False))
    records = query.order_by(Student.id.desc()).all()
    return render_template("admin/students.html", students=records, q=q)


@admin_bp.route("/companies")
@role_required("admin")
def companies():
    q = request.args.get("q", "").strip()
    query = Company.query
    if q:
        query = query.filter(Company.company_name.ilike(f"%{q}%"))
    records = query.order_by(Company.id.desc()).all()
    return render_template("admin/companies.html", companies=records, q=q)


@admin_bp.route("/drives")
@role_required("admin")
def drives():
    records = PlacementDrive.query.order_by(PlacementDrive.id.desc()).all()
    return render_template("admin/drives.html", drives=records)


@admin_bp.route("/applications")
@role_required("admin")
def applications():
    records = Application.query.order_by(Application.id.desc()).all()
    return render_template("admin/applications.html", applications=records)


@admin_bp.route("/company/<int:company_id>/approval/<string:status>", methods=["POST"])
@role_required("admin")
def company_approval(company_id, status):
    company = Company.query.get_or_404(company_id)
    if status not in {"approved", "rejected", "pending"}:
        flash("Invalid approval status.", "danger")
        return redirect(url_for("admin.dashboard"))
    company.approval_status = status
    db.session.commit()
    flash("Company approval updated.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/drive/<int:drive_id>/status/<string:status>", methods=["POST"])
@role_required("admin")
def drive_status(drive_id, status):
    drive = PlacementDrive.query.get_or_404(drive_id)
    if status not in {"approved", "rejected", "closed", "pending"}:
        flash("Invalid drive status.", "danger")
        return redirect(url_for("admin.dashboard"))
    drive.status = status
    db.session.commit()
    flash("Drive status updated.", "success")
    return redirect(request.referrer or url_for("admin.drives"))


@admin_bp.route("/user/<int:user_id>/toggle-active", methods=["POST"])
@role_required("admin")
def toggle_active(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == "admin" and user.id == current_user.id:
        flash("You cannot deactivate your own admin account.", "warning")
        return redirect(request.referrer or url_for("admin.dashboard"))
    user.is_active = not user.is_active
    db.session.commit()
    flash("Account activity status changed.", "info")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/user/<int:user_id>/toggle-blacklist", methods=["POST"])
@role_required("admin")
def toggle_blacklist(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == "admin":
        flash("Admin accounts cannot be blacklisted.", "warning")
        return redirect(request.referrer or url_for("admin.dashboard"))
    user.is_blacklisted = not user.is_blacklisted
    db.session.commit()
    flash("Blacklist status changed.", "info")
    return redirect(request.referrer or url_for("admin.dashboard"))


@admin_bp.route("/student/<int:student_id>/edit", methods=["POST"])
@role_required("admin")
def edit_student(student_id):
    student = Student.query.get_or_404(student_id)
    student.branch = request.form.get("branch", "").strip()
    student.phone = request.form.get("phone", "").strip()
    try:
        student.cgpa = float(request.form.get("cgpa", "0") or 0)
    except ValueError:
        flash("CGPA must be a valid number.", "danger")
        return redirect(request.referrer or url_for("admin.students"))
    db.session.commit()
    flash("Student details updated.", "success")
    return redirect(request.referrer or url_for("admin.students"))


@admin_bp.route("/company/<int:company_id>/edit", methods=["POST"])
@role_required("admin")
def edit_company(company_id):
    company = Company.query.get_or_404(company_id)
    company.company_name = request.form.get("company_name", "").strip()
    company.hr_contact = request.form.get("hr_contact", "").strip()
    company.website = request.form.get("website", "").strip()
    db.session.commit()
    flash("Company details updated.", "success")
    return redirect(request.referrer or url_for("admin.companies"))


@admin_bp.route("/student/<int:student_id>/delete", methods=["POST"])
@role_required("admin")
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    db.session.delete(student.user)
    db.session.commit()
    flash("Student record deleted.", "warning")
    return redirect(url_for("admin.students"))


@admin_bp.route("/company/<int:company_id>/delete", methods=["POST"])
@role_required("admin")
def delete_company(company_id):
    company = Company.query.get_or_404(company_id)
    db.session.delete(company.user)
    db.session.commit()
    flash("Company record deleted.", "warning")
    return redirect(url_for("admin.companies"))
