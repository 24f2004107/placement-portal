from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app import db
from app.models import Company, Student, User

auth_bp = Blueprint("auth", __name__)


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role not in roles:
                flash("Unauthorized access.", "danger")
                return redirect(url_for("auth.redirect_dashboard"))
            if current_user.is_blacklisted or not current_user.is_active:
                flash("Your account is restricted. Contact admin.", "danger")
                logout_user()
                return redirect(url_for("auth.login"))
            return fn(*args, **kwargs)

        return wrapper

    return decorator


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("auth.redirect_dashboard"))
    return render_template("auth/index.html")


@auth_bp.route("/redirect-dashboard")
@login_required
def redirect_dashboard():
    if current_user.role == "admin":
        return redirect(url_for("admin.dashboard"))
    if current_user.role == "company":
        return redirect(url_for("company.dashboard"))
    return redirect(url_for("student.dashboard"))


def handle_login(role_expected, template_name):
    if current_user.is_authenticated:
        return redirect(url_for("auth.redirect_dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()

        if not user or not check_password_hash(user.password_hash, password) or (user.role != role_expected and user.role != "admin"):
            if user and user.role == "admin":
                pass # allow admin to login via any portal for convenience, or restrict. Let's restrict to role.
            if not user or not check_password_hash(user.password_hash, password) or user.role != role_expected:
                flash("Invalid email or password.", "danger")
                return render_template(template_name)

        if user.is_blacklisted or not user.is_active:
            flash("Account inactive or blacklisted.", "danger")
            return render_template(template_name)

        login_user(user)
        flash("Login successful.", "success")
        return redirect(url_for("auth.redirect_dashboard"))

    return render_template(template_name)

@auth_bp.route("/login/student", methods=["GET", "POST"])
def login_student():
    return handle_login("student", "auth/login_student.html")

@auth_bp.route("/login/company", methods=["GET", "POST"])
def login_company():
    return handle_login("company", "auth/login_company.html")

@auth_bp.route("/login/admin", methods=["GET", "POST"])
def login_admin():
    return handle_login("admin", "auth/login_admin.html")


@auth_bp.route("/register/student", methods=["GET", "POST"])
def register_student():
    if current_user.is_authenticated:
        return redirect(url_for("auth.redirect_dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.", "danger")
            return render_template("auth/register_student.html")
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return render_template("auth/register_student.html")

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="student",
            is_active=True,
            is_blacklisted=False,
        )
        db.session.add(user)
        db.session.flush()

        # Capture skills field as well
        student = Student(
            user_id=user.id, 
            branch=request.form.get("branch", "").strip(), 
            phone=request.form.get("phone", "").strip(),
            skills=request.form.get("skills", "").strip()
        )
        db.session.add(student)
        db.session.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login_student"))

    return render_template("auth/register_student.html")


@auth_bp.route("/register/company", methods=["GET", "POST"])
def register_company():
    if current_user.is_authenticated:
        return redirect(url_for("auth.redirect_dashboard"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Name, email and password are required.", "danger")
            return render_template("auth/register_company.html")
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return render_template("auth/register_company.html")

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="company",
            is_active=True,
            is_blacklisted=False,
        )
        db.session.add(user)
        db.session.flush()

        company = Company(
            user_id=user.id,
            company_name=request.form.get("company_name", "").strip() or f"{name} Pvt Ltd",
            hr_contact=request.form.get("hr_contact", "").strip() or name,
            website=request.form.get("website", "").strip(),
            industry=request.form.get("industry", "").strip(),
            approval_status="pending",
        )
        db.session.add(company)
        db.session.commit()
        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("auth.login_company"))

    return render_template("auth/register_company.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.index"))
