import os

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.index"
login_manager.login_message_category = "warning"


def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")

    db.init_app(app)
    login_manager.init_app(app)

    os.makedirs(os.path.join(app.root_path, "static", "uploads"), exist_ok=True)

    from app.models import User
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.company import company_bp
    from app.routes.student import student_bp

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(company_bp, url_prefix="/company")
    app.register_blueprint(student_bp, url_prefix="/student")

    with app.app_context():
        db.create_all()
        seed_admin()

    return app


def seed_admin():
    from app.models import User

    admin = User.query.filter_by(email="admin@portal.com").first()
    if admin:
        return

    seeded_admin = User(
        name="Portal Admin",
        email="admin@portal.com",
        password_hash=generate_password_hash("admin123"),
        role="admin",
        is_active=True,
        is_blacklisted=False,
    )
    db.session.add(seeded_admin)
    db.session.commit()
