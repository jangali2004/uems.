# =============================================================================
# app/routes/association_routes.py — Association Controller
# =============================================================================
# MVC: Controller — routes for association rep actions
# Agile Sprint 2 & 3: Association Management + Event Management
# =============================================================================

from flask import Blueprint, render_template, redirect, url_for, flash, request, Response
from flask_login import login_required, current_user
from functools import wraps
from app.services.association_service import AssociationService
from app.services.event_service import EventService
from app.services.registration_service import AttendanceService
from app.services.report_service import ReportService, FeedbackService
from datetime import datetime

association_bp = Blueprint('association', __name__)


def rep_required(f):
    """Decorator: restrict to approved association reps."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role not in ('association_rep', 'admin'):
            flash('Association representative access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


@association_bp.route('/dashboard')
@login_required
@rep_required
def dashboard():
    """Association representative dashboard."""
    assoc = getattr(current_user, 'association', None)
    stats = {}
    events = []

    if hasattr(current_user, 'association_id') and current_user.association_id:
        stats = ReportService.association_stats(current_user.association_id)
        events = EventService.get_events_by_association(current_user.association_id)

    all_assocs = AssociationService.get_all_associations(status='approved')
    return render_template('association/dashboard.html',
                           stats=stats, events=events,
                           all_assocs=all_assocs, current_user=current_user)


@association_bp.route('/submit', methods=['GET', 'POST'])
@login_required
@rep_required
def submit_association():
    """Submit a new association for admin approval."""
    if request.method == 'POST':
        success, message, assoc = AssociationService.submit_association(
            name=request.form.get('name', '').strip(),
            description=request.form.get('description', '').strip(),
            submitted_by_id=current_user.id,
        )
        flash(message, 'success' if success else 'danger')
        if success:
            return redirect(url_for('association.dashboard'))

    return render_template('association/submit_association.html')


@association_bp.route('/join/<int:assoc_id>', methods=['POST'])
@login_required
@rep_required
def join_association(assoc_id):
    """Link the current rep to an existing approved association."""
    success, message = AssociationService.link_rep_to_association(current_user.id, assoc_id)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('association.dashboard'))


@association_bp.route('/events/create', methods=['GET', 'POST'])
@login_required
@rep_required
def create_event():
    """Create a new event (submitted for admin approval)."""
    if not hasattr(current_user, 'association_id') or not current_user.association_id:
        flash('You must join an approved association before creating events.', 'warning')
        return redirect(url_for('association.dashboard'))

    if request.method == 'POST':
        try:
            start_dt = datetime.strptime(request.form.get('start_datetime'), '%Y-%m-%dT%H:%M')
            end_dt = datetime.strptime(request.form.get('end_datetime'), '%Y-%m-%dT%H:%M')
            deadline_str = request.form.get('registration_deadline', '')
            deadline = datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M') if deadline_str else None
            max_p = request.form.get('max_participants', type=int)

            success, message, event = EventService.create_event(
                title=request.form.get('title', '').strip(),
                description=request.form.get('description', '').strip(),
                location=request.form.get('location', '').strip(),
                category=request.form.get('category', '').strip(),
                start_dt=start_dt,
                end_dt=end_dt,
                registration_deadline=deadline,
                max_participants=max_p,
                association_id=current_user.association_id,
                created_by_id=current_user.id,
            )
            flash(message, 'success' if success else 'danger')
            if success:
                return redirect(url_for('association.dashboard'))
        except ValueError:
            flash('Invalid date format. Please use the date picker.', 'danger')

    return render_template('association/create_event.html')


@association_bp.route('/events/<int:event_id>/attendance')
@login_required
@rep_required
def event_attendance(event_id):
    """View and manage attendance for a specific event."""
    event = EventService.get_event(event_id)
    if not event:
        flash('Event not found.', 'danger')
        return redirect(url_for('association.dashboard'))

    attendance = AttendanceService.get_event_attendance(event_id)
    from app.services.registration_service import RegistrationService
    registrations = RegistrationService.get_event_registrations(event_id)
    feedback = FeedbackService.get_event_feedback(event_id)
    avg_rating = FeedbackService.get_average_rating(event_id)

    return render_template('association/event_attendance.html',
                           event=event, attendance=attendance,
                           registrations=registrations, feedback=feedback,
                           avg_rating=avg_rating)


@association_bp.route('/events/<int:event_id>/checkin', methods=['POST'])
@login_required
@rep_required
def qr_checkin(event_id):
    """Process QR code check-in submitted by rep."""
    qr_data = request.form.get('qr_data', '').strip()
    success, message = AttendanceService.check_in(qr_data)
    flash(message, 'success' if success else 'danger')
    return redirect(url_for('association.event_attendance', event_id=event_id))


@association_bp.route('/events/<int:event_id>/export')
@login_required
@rep_required
def export_registrations(event_id):
    csv_data = ReportService.export_registrations_csv(event_id)
    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment;filename=registrations_{event_id}.csv'},
    )
