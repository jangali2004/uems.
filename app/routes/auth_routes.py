# =============================================================================
# app/routes/auth_routes.py — Authentication Controller
# =============================================================================
# MVC: Controller — handles HTTP requests, delegates to AuthService (logic)
#      and renders Jinja2 templates (View).
# Agile Sprint 1: Authentication System
# =============================================================================

from flask import Blueprint, render_template, redirect, url_for, flash, request, session
from flask_login import current_user, login_required
from app.services.auth_service import AuthService

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login. Redirect to role-appropriate dashboard on success."""


    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember = bool(request.form.get('remember'))

        # Delegate authentication to service layer (MVC: business logic in service)
        success, message, user = AuthService.login(email, password, remember)

        if success:
            flash(message, 'success')
            # OOP — Polymorphism: get_dashboard_url() picks the right page per role
            next_page = request.args.get('next')
            return redirect(next_page or user.get_dashboard_url())
        else:
            flash(message, 'danger')

    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Handle Students Registration."""

    if request.method == 'POST':
        role = request.form.get('role', 'student')
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        full_name = request.form.get('full_name', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return render_template('auth/register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters.', 'danger')
            return render_template('auth/register.html')

        if role == 'student':
            success, message = AuthService.register_student(
                username=username,
                email=email,
                full_name=full_name,
                password=password,
                student_id=request.form.get('student_id', '').strip(),
                faculty=request.form.get('faculty', '').strip(),
                year=request.form.get('year_of_study', type=int),
            )
        else:
            success, message = AuthService.register_association_rep(
                username=username,
                email=email,
                full_name=full_name,
                password=password,
                position=request.form.get('position', '').strip(),
            )

        flash(message, 'success' if success else 'danger')
        if success:
            return redirect(url_for('auth.login'))

    return render_template('auth/register.html')


@auth_bp.route('/logout')
@login_required
def logout():
    AuthService.logout()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile')
@login_required
def profile():
    return render_template('auth/profile.html', user=current_user)
