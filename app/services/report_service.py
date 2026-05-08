# =============================================================================
# app/services/notification_service.py — Notification Logic
# =============================================================================
# Agile Sprint 5: Dashboard & Notifications
# =============================================================================

from app import db
from app.models.models import Notification


class NotificationService:
    """Manages in-app notifications."""

    @staticmethod
    def send(user_id: int, title: str, message: str, type: str = 'info') -> Notification:
        notif = Notification(user_id=user_id, title=title, message=message, type=type)
        db.session.add(notif)
        db.session.commit()
        return notif

    @staticmethod
    def get_unread(user_id: int):
        return Notification.query.filter_by(user_id=user_id, is_read=False)\
                                 .order_by(Notification.created_at.desc()).all()

    @staticmethod
    def get_all(user_id: int):
        return Notification.query.filter_by(user_id=user_id)\
                                 .order_by(Notification.created_at.desc()).limit(50).all()

    @staticmethod
    def mark_all_read(user_id: int) -> None:
        Notification.query.filter_by(user_id=user_id, is_read=False)\
                          .update({'is_read': True})
        db.session.commit()

    @staticmethod
    def unread_count(user_id: int) -> int:
        return Notification.query.filter_by(user_id=user_id, is_read=False).count()


# =============================================================================
# app/services/feedback_service.py — Feedback Logic
# =============================================================================
# Agile Sprint 6: Feedback
# =============================================================================

from app.models.models import Feedback, EventRegistration, Attendance, Event
from sqlalchemy import func


class FeedbackService:
    """Manages post-event feedback submission and retrieval."""

    @staticmethod
    def submit_feedback(student_id: int, event_id: int,
                        rating: int, comment: str = None) -> tuple:
        """
        Business rules:
          - Event must have ended
          - Student must have attended
          - No duplicate feedback
        """
        event = Event.query.get(event_id)
        if not event:
            return False, 'Event not found.'
        if not event.has_ended:
            return False, 'Feedback can only be submitted after the event ends.'

        # Check attendance
        attended = Attendance.query.filter_by(
            student_id=student_id, event_id=event_id).first()
        if not attended:
            return False, 'You can only give feedback for events you attended.'

        # Check duplicate
        existing = Feedback.query.filter_by(
            student_id=student_id, event_id=event_id).first()
        if existing:
            return False, 'You have already submitted feedback for this event.'

        if not (1 <= rating <= 5):
            return False, 'Rating must be between 1 and 5.'

        fb = Feedback(
            event_id=event_id,
            student_id=student_id,
            rating=rating,
            comment=comment,
        )
        db.session.add(fb)
        db.session.commit()
        return True, 'Thank you for your feedback!'

    @staticmethod
    def get_event_feedback(event_id: int):
        return Feedback.query.filter_by(event_id=event_id).all()

    @staticmethod
    def get_average_rating(event_id: int) -> float:
        result = db.session.query(func.avg(Feedback.rating))\
                           .filter_by(event_id=event_id).scalar()
        return round(float(result), 1) if result else 0.0


# =============================================================================
# app/services/report_service.py — Analytics & CSV Export
# =============================================================================
# Agile Sprint 5: Dashboard & Analytics
# =============================================================================

import csv
import io
from app import db
from app.models.models import Event, EventRegistration, Attendance, Feedback, Association
from app.models.user import User, Student
from sqlalchemy import func


class ReportService:
    """Generates dashboard statistics and CSV exports."""

    # ---- Admin dashboard stats ----
    @staticmethod
    def admin_stats() -> dict:
        from app.models.models import Association
        return {
            'total_users': User.query.count(),
            'total_students': Student.query.count(),
            'total_events': Event.query.count(),
            'approved_events': Event.query.filter_by(status='approved').count(),
            'pending_events': Event.query.filter_by(status='pending').count(),
            'total_associations': Association.query.count(),
            'pending_associations': Association.query.filter_by(status='pending').count(),
            'total_registrations': EventRegistration.query.filter_by(status='confirmed').count(),
        }

    # ---- Association dashboard stats ----
    @staticmethod
    def association_stats(association_id: int) -> dict:
        events = Event.query.filter_by(association_id=association_id).all()
        event_ids = [e.id for e in events]

        reg_count = EventRegistration.query.filter(
            EventRegistration.event_id.in_(event_ids),
            EventRegistration.status == 'confirmed'
        ).count() if event_ids else 0

        att_count = Attendance.query.filter(
            Attendance.event_id.in_(event_ids)
        ).count() if event_ids else 0

        return {
            'total_events': len(events),
            'approved_events': sum(1 for e in events if e.status == 'approved'),
            'pending_events': sum(1 for e in events if e.status == 'pending'),
            'total_registrations': reg_count,
            'total_attendance': att_count,
        }

    # ---- Student dashboard stats ----
    @staticmethod
    def student_stats(student_id: int) -> dict:
        from datetime import datetime
        regs = EventRegistration.query.filter_by(
            student_id=student_id, status='confirmed').all()
        event_ids = [r.event_id for r in regs]

        upcoming = sum(
            1 for r in regs
            if r.event and r.event.start_datetime > datetime.utcnow()
        )
        attended = Attendance.query.filter_by(student_id=student_id).count()

        return {
            'registered_events': len(regs),
            'upcoming_events': upcoming,
            'attended_events': attended,
        }

    # ---- CSV export ----
    @staticmethod
    def export_registrations_csv(event_id: int) -> str:
        """Generate CSV of all confirmed registrations for an event."""
        regs = EventRegistration.query.filter_by(
            event_id=event_id, status='confirmed').all()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Registration ID', 'Student Name', 'Email',
                         'Student ID', 'Faculty', 'Registered At'])

        for reg in regs:
            s = Student.query.get(reg.student_id)
            if s:
                writer.writerow([
                    reg.id, s.full_name, s.email,
                    s.student_id or '-', s.faculty or '-',
                    reg.registered_at.strftime('%Y-%m-%d %H:%M'),
                ])

        return output.getvalue()

    @staticmethod
    def export_attendance_csv(event_id: int) -> str:
        """Generate CSV of attendance for an event."""
        records = Attendance.query.filter_by(event_id=event_id).all()

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Student Name', 'Email', 'Student ID',
                         'Check-in Method', 'Checked In At'])

        for att in records:
            s = Student.query.get(att.student_id)
            if s:
                writer.writerow([
                    s.full_name, s.email, s.student_id or '-',
                    att.check_in_method,
                    att.checked_in_at.strftime('%Y-%m-%d %H:%M'),
                ])

        return output.getvalue()
