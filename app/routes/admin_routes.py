# =============================================================================
# app/routes/admin_routes.py — Administrator Controller
# =============================================================================
# MVC: Controller layer — admin-specific HTTP handlers
# Agile Sprint 5: Dashboard & Analytics
# =============================================================================

import datetime
from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, Response
from flask_login import login_required, current_user
from app import db
from app.models.models import Association, Event, EventRegistration, Waitlist, Attendance, Feedback
from app.models.user import User, Student, AssociationRepresentative

# Try to import services - they might not all be available
try:
    from app.services.association_service import AssociationService
except ImportError:
    AssociationService = None

try:
    from app.services.event_service import EventService
except ImportError:
    EventService = None

try:
    from app.services.report_service import ReportService
except ImportError:
    ReportService = None

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator: restrict route to admin users only."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated


# =============================================================================
# DASHBOARD
# =============================================================================

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    """Admin dashboard with system-wide statistics."""
    pending_assocs = Association.query.filter_by(status='pending').order_by(Association.created_at.desc()).all()
    approved_assocs = Association.query.filter_by(status='approved').all()
    
    stats = {
        'total_users': User.query.count(),
        'total_students': Student.query.count(),
        'total_reps': AssociationRepresentative.query.count(),
        'total_associations': Association.query.count(),
        'approved_associations': len(approved_assocs),
        'pending_associations': len(pending_assocs),
        'total_events': Event.query.count(),
        'upcoming_events': Event.query.filter(Event.start_datetime > datetime.datetime.utcnow()).count(),
        'total_registrations': EventRegistration.query.count()
    }
    
    return render_template(
        'admin/dashboard.html',
        pending_assocs=pending_assocs,
        approved_assocs=approved_assocs,
        stats=stats
    )


# =============================================================================
# ASSOCIATION MANAGEMENT
# =============================================================================

@admin_bp.route('/associations')
@login_required
@admin_required
def associations():
    """List all associations."""
    all_assocs = Association.query.order_by(Association.created_at.desc()).all()
    return render_template('admin/associations.html', associations=all_assocs)


@admin_bp.route('/associations/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_association():
    """Create a new association."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        # Get the checkbox value
        should_approve = request.form.get('is_approved') == 'on'
        
        if not name:
            flash('Association name is required.', 'danger')
            return redirect(url_for('admin.create_association'))
        
        existing = Association.query.filter_by(name=name).first()
        if existing:
            flash(f'An association with the name "{name}" already exists.', 'danger')
            return redirect(url_for('admin.create_association'))
        
        try:
            # Fix: Use 'status' and 'submitted_by' instead of 'is_approved'
            association = Association(
                name=name,
                description=description,
                status='approved' if should_approve else 'pending',
                submitted_by=current_user.id  # Required by your model
            )
            
            # If approved now, set the admin details using your model method
            if should_approve:
                association.approve(current_user.id)
            
            db.session.add(association)
            db.session.commit()
            
            flash(f'Association "{association.name}" created successfully!', 'success')
            return redirect(url_for('admin.associations'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating association: {str(e)}', 'danger')
            return redirect(url_for('admin.create_association'))
    
    return render_template('admin/create_association.html')



@admin_bp.route('/associations/<int:assoc_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_association(assoc_id):
    """Approve an association."""
    association = Association.query.get_or_404(assoc_id)
    
    if AssociationService:
        success, message = AssociationService.approve_association(assoc_id, current_user.id)
        flash(message, 'success' if success else 'danger')
    else:
        association.is_approved = True
        association.status = 'approved'
        association.approved_by = current_user.id
        association.approved_at = datetime.datetime.utcnow()
        db.session.commit()
        flash(f'Association "{association.name}" has been approved.', 'success')
    
    return redirect(url_for('admin.associations'))


@admin_bp.route('/associations/<int:assoc_id>/reject', methods=['POST'])
@login_required
@admin_required
def reject_association(assoc_id):
    """Reject an association."""
    association = Association.query.get_or_404(assoc_id)
    
    if AssociationService:
        success, message = AssociationService.reject_association(assoc_id)
        flash(message, 'success' if success else 'danger')
    else:
        association.is_approved = False
        association.status = 'rejected'
        db.session.commit()
        flash(f'Association "{association.name}" has been rejected.', 'warning')
    
    return redirect(url_for('admin.associations'))


@admin_bp.route('/associations/<int:association_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_association(association_id):
    """Delete an association."""
    association = Association.query.get_or_404(association_id)
    
    try:
        db.session.delete(association)
        db.session.commit()
        flash(f'Association "{association.name}" has been deleted.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deleting association: {str(e)}', 'danger')
    
    return redirect(url_for('admin.associations'))


# =============================================================================
# EVENT MANAGEMENT
# =============================================================================

# =============================================================================
# EVENT MANAGEMENT
# =============================================================================

@admin_bp.route('/events')
@login_required
@admin_required
def events():
    """List all events for management."""
    # Updated: Show all events, not just pending, so admin can see everything
    all_events = Event.query.order_by(Event.start_datetime.desc()).all()
    return render_template('admin/events.html', events=all_events)


# =============================================================================
# EVENT MANAGEMENT
# =============================================================================

@admin_bp.route('/events/create', methods=['GET', 'POST'])
@login_required
@admin_required
def new_event():
    """Create a new event that is immediately approved and visible in browse."""
    if request.method == 'POST':
        try:
            # 1. Parse dates (HTML5 format: YYYY-MM-DDTHH:MM)
            start_dt = datetime.datetime.strptime(request.form.get('start_datetime'), '%Y-%m-%dT%H:%M')
            end_dt = datetime.datetime.strptime(request.form.get('end_datetime'), '%Y-%m-%dT%H:%M')
            
            # 2. Create Event with 'approved' status directly
            event = Event(
                title=request.form.get('title'),
                description=request.form.get('description'),
                location=request.form.get('location'),
                category=request.form.get('category'),
                start_datetime=start_dt,
                end_datetime=end_dt,
                association_id=request.form.get('association_id', type=int),
                max_participants=request.form.get('max_participants', type=int),
                created_by=current_user.id,
                status='approved',  
                approved_by=current_user.id,
                approved_at=datetime.datetime.utcnow()
            )
            
            db.session.add(event)
            db.session.commit()
            
            flash(f'Event "{event.title}" created and published live!', 'success')
            return redirect(url_for('events.browse'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating event: {str(e)}', 'danger')
            return redirect(url_for('admin.new_event'))

    # GET request: Load associations for the dropdown
    associations = Association.query.filter_by(status='approved').all()
    return render_template('admin/create_event.html', associations=associations)

# Added to fix sidebar "Users" link
@admin_bp.route('/users')
@login_required
@admin_required
def users():
    """List all system users."""
    all_users = User.query.all()
    return render_template('admin/users.html', users=all_users)




# =============================================================================
# REPORTS & ANALYTICS
# =============================================================================

@admin_bp.route('/events/<int:event_id>/export/registrations')
@login_required
@admin_required
def export_registrations(event_id):
    """Export event registrations as CSV."""
    if ReportService:
        csv_data = ReportService.export_registrations_csv(event_id)
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment;filename=registrations_{event_id}.csv'},
        )
    else:
        flash('Report service is not available.', 'danger')
        return redirect(url_for('admin.dashboard'))


@admin_bp.route('/events/<int:event_id>/export/attendance')
@login_required
@admin_required
def export_attendance(event_id):
    """Export event attendance as CSV."""
    if ReportService:
        csv_data = ReportService.export_attendance_csv(event_id)
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment;filename=attendance_{event_id}.csv'},
        )
    else:
        flash('Report service is not available.', 'danger')
        return redirect(url_for('admin.dashboard'))