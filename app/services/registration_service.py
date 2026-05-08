# =============================================================================
# app/services/registration_service.py — Registration & Waitlist Logic
# =============================================================================
# OOP — Abstraction: capacity checks, waitlist promotion, QR generation here.
# Agile Sprint 4: Registration & Waitlist
# =============================================================================

import os
import qrcode
from datetime import datetime
from flask import current_app
from app import db
from app.models.models import (
    Event, EventRegistration, Waitlist, Notification, Attendance
)
from app.models.user import Student


class RegistrationService:
    """
    Manages student event registrations, cancellations, and waitlist logic.
    """

    @staticmethod
    def register_student(student_id: int, event_id: int) -> tuple:
        """
        Register a student for an event.
        Business rules:
          - No duplicate registrations
          - Respect registration deadline
          - If full → add to waitlist
        """
        event = Event.query.get(event_id)
        if not event:
            return False, 'Event not found.'

        if not event.is_registration_open:
            return False, 'Registration is closed for this event.'

        # Check duplicate
        existing_reg = EventRegistration.query.filter_by(
            student_id=student_id, event_id=event_id).first()
        if existing_reg and existing_reg.status == 'confirmed':
            return False, 'You are already registered for this event.'

        # Check if already on waitlist
        existing_wait = Waitlist.query.filter_by(
            student_id=student_id, event_id=event_id).first()
        if existing_wait:
            return False, f'You are already on the waitlist (position {existing_wait.position}).'

        # ---- Check capacity ----
        if event.is_full:
            return RegistrationService._add_to_waitlist(student_id, event)

        # ---- Confirmed registration ----
        reg = EventRegistration(
            student_id=student_id,
            event_id=event_id,
            status='confirmed',
        )
        db.session.add(reg)
        db.session.flush()  # get reg.id before generating QR

        # Generate QR code (Sprint 6)
        qr_path = RegistrationService._generate_qr(reg.id, student_id, event_id)
        reg.qr_code_path = qr_path

        # Notification
        notif = Notification(
            user_id=student_id,
            title='Registration Confirmed!',
            message=f'You are registered for "{event.title}" on {event.start_datetime.strftime("%d %b %Y %H:%M")}.',
            type='success',
        )
        db.session.add(notif)
        db.session.commit()
        return True, 'Successfully registered! Check your notifications for details.'

    @staticmethod
    def _add_to_waitlist(student_id: int, event: Event) -> tuple:
        """Add a student to the waitlist for a full event."""
        # Determine next position
        last = Waitlist.query.filter_by(event_id=event.id)\
                             .order_by(Waitlist.position.desc()).first()
        position = (last.position + 1) if last else 1

        wait = Waitlist(student_id=student_id, event_id=event.id, position=position)
        db.session.add(wait)

        notif = Notification(
            user_id=student_id,
            title='Added to Waitlist',
            message=f'"{event.title}" is full. You are #{ position } on the waitlist.',
            type='info',
        )
        db.session.add(notif)
        db.session.commit()
        return True, f'Event is full. You have been added to the waitlist at position {position}.'

    @staticmethod
    def cancel_registration(student_id: int, event_id: int) -> tuple:
        """
        Cancel a confirmed registration.
        After cancellation, promote the first waitlist entry.
        """
        reg = EventRegistration.query.filter_by(
            student_id=student_id, event_id=event_id, status='confirmed').first()
        if not reg:
            return False, 'No active registration found.'

        reg.status = 'cancelled'
        db.session.flush()

        # Promote first person on waitlist
        RegistrationService._promote_from_waitlist(event_id)
        db.session.commit()
        return True, 'Registration cancelled.'

    @staticmethod
    def _promote_from_waitlist(event_id: int) -> None:
        """
        Promote the first waitlist entry to a confirmed registration.
        Called automatically after a cancellation.
        """
        first_wait = Waitlist.query.filter_by(event_id=event_id)\
                                   .order_by(Waitlist.position).first()
        if not first_wait:
            return  # Nobody waiting

        event = Event.query.get(event_id)

        # Create registration
        reg = EventRegistration(
            student_id=first_wait.student_id,
            event_id=event_id,
            status='confirmed',
        )
        db.session.add(reg)
        db.session.flush()

        # QR code
        qr_path = RegistrationService._generate_qr(reg.id, first_wait.student_id, event_id)
        reg.qr_code_path = qr_path

        # Remove from waitlist
        db.session.delete(first_wait)

        # Re-number remaining waitlist positions
        remaining = Waitlist.query.filter_by(event_id=event_id)\
                                  .order_by(Waitlist.position).all()
        for i, w in enumerate(remaining, start=1):
            w.position = i

        # Notify promoted student
        notif = Notification(
            user_id=first_wait.student_id,
            title='Waitlist Promotion!',
            message=f'Good news! A spot opened for "{event.title}". You are now confirmed!',
            type='success',
        )
        db.session.add(notif)

    @staticmethod
    def _generate_qr(registration_id: int, student_id: int, event_id: int) -> str:
        """
        Generate a QR code image for check-in.
        The QR encodes registration_id|student_id|event_id.
        Returns the relative path to the saved image.
        """
        data = f'{registration_id}|{student_id}|{event_id}'
        img = qrcode.make(data)

        folder = current_app.config.get('QR_FOLDER', 'app/static/qrcodes')
        os.makedirs(folder, exist_ok=True)

        filename = f'qr_{registration_id}.png'
        filepath = os.path.join(folder, filename)
        img.save(filepath)

        return f'qrcodes/{filename}'  # relative to static/

    @staticmethod
    def get_student_registrations(student_id: int):
        return EventRegistration.query.filter_by(
            student_id=student_id, status='confirmed').all()

    @staticmethod
    def get_event_registrations(event_id: int):
        return EventRegistration.query.filter_by(
            event_id=event_id, status='confirmed').all()


# =============================================================================
# app/services/attendance_service.py — QR Check-In Logic
# =============================================================================
# Agile Sprint 6: QR Attendance
# =============================================================================

class AttendanceService:
    """Handles QR-code-based check-in and attendance recording."""

    @staticmethod
    def check_in(qr_data: str) -> tuple:
        """
        Process a QR code scan.
        qr_data format: 'registration_id|student_id|event_id'
        """
        try:
            parts = qr_data.strip().split('|')
            reg_id, student_id, event_id = int(parts[0]), int(parts[1]), int(parts[2])
        except (ValueError, IndexError):
            return False, 'Invalid QR code.'

        reg = EventRegistration.query.filter_by(
            id=reg_id, student_id=student_id,
            event_id=event_id, status='confirmed').first()
        if not reg:
            return False, 'Registration not found or already cancelled.'

        # Already checked in?
        existing = Attendance.query.filter_by(
            student_id=student_id, event_id=event_id).first()
        if existing:
            return False, 'Student has already been checked in.'

        attendance = Attendance(
            registration_id=reg_id,
            event_id=event_id,
            student_id=student_id,
        )
        db.session.add(attendance)

        # Notify student
        event = Event.query.get(event_id)
        notif = Notification(
            user_id=student_id,
            title='Attendance Recorded',
            message=f'Your attendance at "{event.title}" has been recorded.',
            type='info',
        )
        db.session.add(notif)
        db.session.commit()
        return True, 'Check-in successful!'

    @staticmethod
    def manual_check_in(student_id: int, event_id: int) -> tuple:
        """Manual check-in by association rep (alternative to QR)."""
        reg = EventRegistration.query.filter_by(
            student_id=student_id, event_id=event_id, status='confirmed').first()
        if not reg:
            return False, 'No confirmed registration found for this student.'

        existing = Attendance.query.filter_by(
            student_id=student_id, event_id=event_id).first()
        if existing:
            return False, 'Already checked in.'

        attendance = Attendance(
            registration_id=reg.id,
            event_id=event_id,
            student_id=student_id,
            check_in_method='manual',
        )
        db.session.add(attendance)
        db.session.commit()
        return True, 'Manual check-in successful.'

    @staticmethod
    def get_event_attendance(event_id: int):
        return Attendance.query.filter_by(event_id=event_id).all()
