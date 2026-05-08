# =============================================================================
# app/routes/event_routes.py — Public Event Browsing Controller
# =============================================================================
# MVC: Controller — public-facing event browsing
# Agile Sprint 3 & 4: Event Management + Registration
# =============================================================================

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.services.event_service import EventService
from app.services.registration_service import RegistrationService

event_bp = Blueprint('events', __name__)


@event_bp.route('/')
@login_required
def browse():
    """Browse all approved, upcoming events with search and filter."""
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    events = EventService.get_approved_events(search=search or None, category=category or None)
    categories = EventService.get_categories()
    return render_template('events/browse.html',
                           events=events, categories=categories,
                           search=search, selected_category=category)


@event_bp.route('/<int:event_id>')
@login_required
def detail(event_id):
    """Event detail page."""
    event = EventService.get_event(event_id)
    if not event or event.status != 'approved':
        flash('Event not found.', 'danger')
        return redirect(url_for('events.browse'))

    # Check if current user is registered (for students)
    is_registered = False
    is_waitlisted = False
    waitlist_position = None

    if current_user.role == 'student':
        from app.models.models import EventRegistration, Waitlist
        reg = EventRegistration.query.filter_by(
            student_id=current_user.id, event_id=event_id, status='confirmed').first()
        is_registered = bool(reg)

        wait = Waitlist.query.filter_by(
            student_id=current_user.id, event_id=event_id).first()
        if wait:
            is_waitlisted = True
            waitlist_position = wait.position

    return render_template('events/detail.html',
                           event=event,
                           is_registered=is_registered,
                           is_waitlisted=is_waitlisted,
                           waitlist_position=waitlist_position)


@event_bp.route('/<int:event_id>/register', methods=['POST'])
@login_required
def register(event_id):
    """Register current student for an event."""
    if current_user.role != 'student':
        flash('Only students can register for events.', 'warning')
        return redirect(url_for('events.detail', event_id=event_id))

    success, message = RegistrationService.register_student(current_user.id, event_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('events.detail', event_id=event_id))


@event_bp.route('/<int:event_id>/cancel', methods=['POST'])
@login_required
def cancel_registration(event_id):
    """Cancel current student's registration."""
    if current_user.role != 'student':
        flash('Only students can cancel registrations.', 'warning')
        return redirect(url_for('events.detail', event_id=event_id))

    success, message = RegistrationService.cancel_registration(current_user.id, event_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('events.detail', event_id=event_id))


# =============================================================================
# app/routes/student_routes.py — Student Controller
# =============================================================================
# Agile Sprint 4 & 5 & 6: Registration, Dashboard, Feedback
# =============================================================================

from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file
from flask_login import login_required, current_user
from app.services.report_service import ReportService, FeedbackService, NotificationService
from app.models.models import EventRegistration, Attendance, Waitlist
import os

student_bp = Blueprint('student', __name__)


def student_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'student':
            flash('Student access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@student_bp.route('/dashboard')
@login_required
@student_required
def dashboard():
    """Student personal dashboard."""
    stats = ReportService.student_stats(current_user.id)

    # Upcoming confirmed registrations
    from app.models.models import Event
    from datetime import datetime
    regs = EventRegistration.query.filter_by(
        student_id=current_user.id, status='confirmed').all()
    upcoming = [r for r in regs if r.event and r.event.start_datetime > datetime.utcnow()]
    past = [r for r in regs if r.event and r.event.has_ended]

    waitlists = Waitlist.query.filter_by(student_id=current_user.id)\
                              .order_by(Waitlist.added_at.desc()).all()

    notifs = NotificationService.get_all(current_user.id)
    NotificationService.mark_all_read(current_user.id)

    return render_template('student/dashboard.html',
                           stats=stats,
                           upcoming_regs=upcoming,
                           past_regs=past,
                           waitlists=waitlists,
                           notifications=notifs)


@student_bp.route('/registration/<int:reg_id>/qr')
@login_required
@student_required
def view_qr(reg_id):
    """Display QR code for a registration."""
    from app.models.models import EventRegistration
    reg = EventRegistration.query.filter_by(
        id=reg_id, student_id=current_user.id, status='confirmed').first()
    if not reg or not reg.qr_code_path:
        flash('QR code not found.', 'danger')
        return redirect(url_for('student.dashboard'))
    return render_template('student/qr_view.html', reg=reg)


@student_bp.route('/feedback/<int:event_id>', methods=['GET', 'POST'])
@login_required
@student_required
def submit_feedback(event_id):
    """Submit post-event feedback."""
    from app.services.event_service import EventService
    event = EventService.get_event(event_id)
    if not event:
        flash('Event not found.', 'danger')
        return redirect(url_for('student.dashboard'))

    if request.method == 'POST':
        rating = request.form.get('rating', type=int)
        comment = request.form.get('comment', '').strip()
        success, message = FeedbackService.submit_feedback(
            current_user.id, event_id, rating, comment)
        flash(message, 'success' if success else 'danger')
        if success:
            return redirect(url_for('student.dashboard'))

    return render_template('student/feedback.html', event=event)
