# =============================================================================
# app/services/event_service.py — Event Business Logic
# =============================================================================
# OOP — Abstraction: complex event workflow encapsulated here.
# Agile Sprint 3: Event Management
# =============================================================================

from datetime import datetime
from app import db
from app.models.models import Event, Notification, Association
from app.models.user import AssociationRepresentative


class EventService:
    """Handles event creation, approval, and browsing."""

    @staticmethod
    def create_event(title: str, description: str, location: str,
                     category: str, start_dt: datetime, end_dt: datetime,
                     registration_deadline: datetime, max_participants: int,
                     association_id: int, created_by_id: int) -> tuple:
        """
        Create a new event in 'pending' status (awaiting admin approval).
        Business rule: association must be approved.
        """
        assoc = Association.query.get(association_id)
        if not assoc or not assoc.is_approved:
            return False, 'Your association must be approved before creating events.', None

        if end_dt <= start_dt:
            return False, 'End time must be after start time.', None

        event = Event(
            title=title,
            description=description,
            location=location,
            category=category,
            start_datetime=start_dt,
            end_datetime=end_dt,
            registration_deadline=registration_deadline,
            max_participants=max_participants if max_participants else None,
            association_id=association_id,
            created_by=created_by_id,
            status='pending',
        )
        db.session.add(event)
        db.session.commit()
        return True, 'Event submitted for admin approval.', event

    @staticmethod
    def approve_event(event_id: int, admin_id: int) -> tuple:
        """Admin approves an event, making it visible to students."""
        event = Event.query.get(event_id)
        if not event:
            return False, 'Event not found.'

        event.approve(admin_id)

        # Notify the creator
        notif = Notification(
            user_id=event.created_by,
            title='Event Approved!',
            message=f'Your event "{event.title}" has been approved and is now live.',
            type='success',
        )
        db.session.add(notif)
        db.session.commit()
        return True, f'Event "{event.title}" approved.'

    @staticmethod
    def reject_event(event_id: int) -> tuple:
        """Admin rejects an event."""
        event = Event.query.get(event_id)
        if not event:
            return False, 'Event not found.'

        event.reject()

        notif = Notification(
            user_id=event.created_by,
            title='Event Not Approved',
            message=f'Your event "{event.title}" was not approved. Please contact admin for details.',
            type='warning',
        )
        db.session.add(notif)
        db.session.commit()
        return True, f'Event "{event.title}" rejected.'

    @staticmethod
    def get_approved_events(search: str = None, category: str = None):
        """Return all approved upcoming events, with optional filters."""
        q = Event.query.filter_by(status='approved')
        q = q.filter(Event.end_datetime >= datetime.utcnow())

        if search:
            q = q.filter(
                Event.title.ilike(f'%{search}%') |
                Event.description.ilike(f'%{search}%') |
                Event.location.ilike(f'%{search}%')
            )
        if category:
            q = q.filter_by(category=category)

        return q.order_by(Event.start_datetime).all()

    @staticmethod
    def get_event(event_id: int):
        return Event.query.get(event_id)

    @staticmethod
    def get_events_by_association(association_id: int):
        return Event.query.filter_by(association_id=association_id)\
                    .order_by(Event.created_at.desc()).all()

    @staticmethod
    def get_pending_events():
        return Event.query.filter_by(status='pending')\
                    .order_by(Event.created_at.desc()).all()

    @staticmethod
    def get_categories():
        """Return distinct event categories for filter dropdown."""
        rows = db.session.query(Event.category)\
                         .filter(Event.category != None)\
                         .distinct().all()
        return [r[0] for r in rows if r[0]]
