# =============================================================================
# app/__init__.py — Application Factory
# =============================================================================
# OOP: Factory pattern — creates the Flask app with all extensions attached.
# Agile Sprint 1: Core application setup enabling all future sprints.
# =============================================================================

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
import os
from app.extensions import db, login_manager
# ---------------------------------------------------------------------------
# Extension instances (created here, initialised in create_app)


def create_app(config_name='default'):
    """
    Application factory function.
    Returns a fully configured Flask application instance.
    """
    app = Flask(__name__)

    # Load configuration
    from config import config_map
    app.config.from_object(config_map[config_name])

    # Ensure instance folders exist
    os.makedirs(app.config.get('UPLOAD_FOLDER', 'app/static/uploads'), exist_ok=True)
    os.makedirs(app.config.get('QR_FOLDER', 'app/static/qrcodes'), exist_ok=True)
    os.makedirs('instance', exist_ok=True)

    # Initialise extensions
    db.init_app(app)
    login_manager.init_app(app)

    # -----------------------------------------------------------------------
    # Register Blueprints (Controllers in MVC)
    # Each blueprint = one controller handling a feature area
    # -----------------------------------------------------------------------
    from app.routes.auth_routes import auth_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.association_routes import association_bp
    from app.routes.event_routes import event_bp
    from app.routes.student_routes import student_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(association_bp, url_prefix='/association')
    app.register_blueprint(event_bp, url_prefix='/events')
    app.register_blueprint(student_bp, url_prefix='/student')

    # -----------------------------------------------------------------------
    # User loader for Flask-Login (Sprint 1)
    # -----------------------------------------------------------------------
    from app.models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # -----------------------------------------------------------------------
    # Root redirect
    # -----------------------------------------------------------------------
    from flask import redirect, url_for

    @app.route('/')
    def index():
        return redirect(url_for('auth.login'))

    # Create all tables on first run
    with app.app_context():
        db.create_all()
        _seed_admin(app)

    return app


def _seed_admin(app):
    """
    Create a default administrator account if none exists.
    Runs once on application startup.
    """
    from app.models.user import User
    from werkzeug.security import generate_password_hash

    if not User.query.filter_by(role='admin').first():
        admin = User(
            username='admin',
            email='admin@university.edu',
            full_name='System Administrator',
            role='admin',
            is_active=True,
        )
        admin.set_password('Admin@1234')
        db.session.add(admin)
        db.session.commit()
        print('✅  Default admin created: admin@university.edu / Admin@1234')
