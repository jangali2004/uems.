# =============================================================================
# app/services/auth_service.py — Authentication Service
# =============================================================================
# OOP — Abstraction: all authentication logic lives here, not in routes.
# MVC: Service layer separates business logic from Controllers (routes).
# Agile Sprint 1: Authentication System
# =============================================================================

from datetime import datetime
from flask_login import login_user, logout_user
from app import db
from app.models.user import User, Student, AssociationRepresentative, Administrator


class AuthService:
    """
    Handles all authentication operations.

    OOP — Abstraction: routes call simple methods like register_student()
    without knowing the internal steps (hash password, pick subclass, etc.).
    """

    @staticmethod
    def register_student(username: str, email: str, full_name: str,
                         password: str, student_id: str = None,
                         faculty: str = None, year: int = None) -> tuple:
        """
        Register a new student account.
        Returns (success: bool, message: str).
        """
        # Business rule: email and username must be unique
        if User.query.filter_by(email=email).first():
            return False, 'Email is already registered.'
        if User.query.filter_by(username=username).first():
            return False, 'Username is already taken.'

        student = Student(
            username=username,
            email=email,
            full_name=full_name,
            role='student',
            student_id=student_id,
            faculty=faculty,
            year_of_study=year,
        )
        student.set_password(password)

        db.session.add(student)
        db.session.commit()
        return True, 'Account created successfully. Please log in.'

    @staticmethod
    def register_association_rep(username: str, email: str, full_name: str,
                                  password: str, position: str = None) -> tuple:
        """Register a new association representative."""
        if User.query.filter_by(email=email).first():
            return False, 'Email is already registered.'
        if User.query.filter_by(username=username).first():
            return False, 'Username is already taken.'

        rep = AssociationRepresentative(
            username=username,
            email=email,
            full_name=full_name,
            role='association_rep',
            position=position,
        )
        rep.set_password(password)

        db.session.add(rep)
        db.session.commit()
        return True, 'Representative account created. Please log in.'

    @staticmethod
    def login(email: str, password: str, remember: bool = False) -> tuple:
        """
        Authenticate a user by email + password.
        Returns (success: bool, message: str, user_or_None).
        """
        user = User.query.filter_by(email=email).first()

        if not user:
            return False, 'No account found with that email.', None

        if not user.check_password(password):
            return False, 'Incorrect password.', None

        if not user.is_active:
            return False, 'Your account has been deactivated.', None

        # Update last login timestamp
        user.last_login = datetime.utcnow()
        db.session.commit()

        login_user(user, remember=remember)
        return True, 'Logged in successfully.', user

    @staticmethod
    def logout() -> None:
        """Log out the current user."""
        logout_user()

    @staticmethod
    def change_password(user: User, old_password: str, new_password: str) -> tuple:
        """Change a user's password after verifying the old one."""
        if not user.check_password(old_password):
            return False, 'Current password is incorrect.'
        user.set_password(new_password)
        db.session.commit()
        return True, 'Password changed successfully.'
