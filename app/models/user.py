# =============================================================================
# app/models/user.py — User Model (Base + Subclasses)
# =============================================================================
# OOP PRINCIPLES DEMONSTRATED:
#   Encapsulation  — password stored as hash, never plain text
#   Inheritance    — Student, AssociationRepresentative, Administrator
#                    all inherit from User
#   Polymorphism   — get_dashboard_url() behaves differently per role
#   Abstraction    — business logic delegated to service layer
#
# MVC: Model layer — defines the data structure and database schema
# Agile Sprint 1: Authentication System
# =============================================================================

from app import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from app.extensions import db
from flask import url_for
# =============================================================================
# BASE MODEL: User
# =============================================================================
class User(UserMixin, db.Model):
    """
    Base User class — shared attributes for all user types.

    OOP — Encapsulation:
        Password is stored as a hash. The set_password() and check_password()
        methods control all access to the password field.

    OOP — Inheritance:
        Student, AssociationRepresentative, and Administrator extend this class
        via SQLAlchemy's joined-table inheritance.
    """
    __tablename__ = 'users'

    # SQLAlchemy joined-table inheritance discriminator
    type = db.Column(db.String(50))
    __mapper_args__ = {
        'polymorphic_identity': 'user',
        'polymorphic_on': type,
    }

    # --------------- Columns ---------------
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    full_name = db.Column(db.String(150), nullable=False)
    _password_hash = db.Column('password_hash', db.String(256), nullable=False)

    # role drives polymorphic dashboard routing
    role = db.Column(
        db.Enum('student', 'association_rep', 'admin', name='user_roles'),
        nullable=False,
        default='student',
    )

    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)

    # --------------- Relationships ---------------
    notifications = db.relationship('Notification', backref='recipient', lazy='dynamic')

    # --------------- Encapsulation: password ---------------
    def set_password(self, password: str) -> None:
        """Hash and store the password. Never stores plain text."""
        self._password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plain-text password against the stored hash."""
        return check_password_hash(self._password_hash, password)

    # --------------- Polymorphism: dashboard routing ---------------
    def get_dashboard_url(self) -> str:
            """
            OOP — Polymorphism:
            Each subclass overrides this to return its own dashboard URL.
            Calling code never needs to know the user's role.
            """
            from flask import url_for
            if self.role == 'admin':
                return url_for('admin.dashboard')
            elif self.role == 'student':
                return url_for('student.dashboard')
            elif self.role == 'association_rep':
                return url_for('association.dashboard')
            else:
                return url_for(main.home)

    def can_create_events(self) -> bool:
        """OOP — Polymorphism: only reps and admins return True."""
        return False

    def can_approve(self) -> bool:
        """OOP — Polymorphism: only admins return True."""
        return False

    # --------------- Flask-Login required ---------------
    def get_id(self):
        return str(self.id)

    def __repr__(self):
        return f'<User {self.username} ({self.role})>'


# =============================================================================
# SUBCLASS: Student
# =============================================================================
class Student(User):
    """
    OOP — Inheritance: extends User with student-specific fields.
    Students can browse events and register/attend them.
    """
    __tablename__ = 'students'
    __mapper_args__ = {'polymorphic_identity': 'student'}

    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    student_id = db.Column(db.String(20), unique=True, nullable=True)
    faculty = db.Column(db.String(100), nullable=True)
    year_of_study = db.Column(db.Integer, nullable=True)

    # Relationships
    registrations = db.relationship('EventRegistration', backref='student', lazy='dynamic')
    feedback_given = db.relationship('Feedback', backref='student', lazy='dynamic')
    waitlists = db.relationship('Waitlist', backref='student', lazy='dynamic')

    # OOP — Polymorphism
    def get_dashboard_url(self) -> str:
        return '/student/dashboard'

    def can_create_events(self) -> bool:
        return False


# =============================================================================
# SUBCLASS: AssociationRepresentative
# =============================================================================
class AssociationRepresentative(User):
    """
    OOP — Inheritance: extends User with association-rep fields.
    Reps manage their association and create events.
    """
    __tablename__ = 'association_representatives'
    __mapper_args__ = {'polymorphic_identity': 'association_rep'}

    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    position = db.Column(db.String(100), nullable=True)
    association_id = db.Column(db.Integer, db.ForeignKey('associations.id'), nullable=True)

    # OOP — Polymorphism
    def get_dashboard_url(self) -> str:
        return '/association/dashboard'

    def can_create_events(self) -> bool:
        return True


# =============================================================================
# SUBCLASS: Administrator
# =============================================================================
class Administrator(User):
    """
    OOP — Inheritance: extends User with admin-specific fields.
    Admins approve associations, events, and manage the system.
    """
    __tablename__ = 'administrators'
    __mapper_args__ = {'polymorphic_identity': 'admin'}

    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True)
    department = db.Column(db.String(100), nullable=True)

    # OOP — Polymorphism
    def get_dashboard_url(self) -> str:
        return '/admin/dashboard'

    def can_create_events(self) -> bool:
        return True

    def can_approve(self) -> bool:
        return True
