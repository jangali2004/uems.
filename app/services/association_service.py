# =============================================================================
# app/services/association_service.py — Association Business Logic
# =============================================================================
# OOP — Abstraction: complex approval workflow hidden from controllers.
# Agile Sprint 2: Association Management
# =============================================================================

from app import db
from app.models.models import Association, Notification
from app.models.user import AssociationRepresentative
from datetime import datetime


class AssociationService:
    """Handles association creation, approval, and management."""

    @staticmethod
    def submit_association(name: str, description: str,
                            submitted_by_id: int, logo_url: str = None) -> tuple:
        """
        Submit a new association for admin approval.
        Business rule: name must be unique.
        """
        if Association.query.filter_by(name=name).first():
            return False, f'An association named "{name}" already exists.', None

        assoc = Association(
            name=name,
            description=description,
            logo_url=logo_url,
            submitted_by=submitted_by_id,
            status='pending',
        )
        db.session.add(assoc)
        db.session.commit()
        return True, 'Association submitted for admin approval.', assoc

    @staticmethod
    def approve_association(association_id: int, admin_id: int) -> tuple:
        """Admin approves an association."""
        assoc = Association.query.get(association_id)
        if not assoc:
            return False, 'Association not found.'

        assoc.approve(admin_id)

        # Notify all reps linked to this association
        reps = AssociationRepresentative.query.filter_by(association_id=association_id).all()
        for rep in reps:
            notif = Notification(
                user_id=rep.id,
                title='Association Approved!',
                message=f'Your association "{assoc.name}" has been approved. You can now create events.',
                type='success',
            )
            db.session.add(notif)

        db.session.commit()
        return True, f'Association "{assoc.name}" approved.'

    @staticmethod
    def reject_association(association_id: int) -> tuple:
        """Admin rejects an association."""
        assoc = Association.query.get(association_id)
        if not assoc:
            return False, 'Association not found.'

        assoc.reject()
        db.session.commit()
        return True, f'Association "{assoc.name}" rejected.'

    @staticmethod
    def link_rep_to_association(rep_id: int, association_id: int) -> tuple:
        """Link a representative account to an approved association."""
        rep = AssociationRepresentative.query.get(rep_id)
        if not rep:
            return False, 'Representative not found.'
        assoc = Association.query.get(association_id)
        if not assoc or not assoc.is_approved:
            return False, 'Association not found or not approved.'
        rep.association_id = association_id
        db.session.commit()
        return True, f'Linked to association "{assoc.name}".'

    @staticmethod
    def get_all_associations(status: str = None):
        """Return associations, optionally filtered by status."""
        q = Association.query
        if status:
            q = q.filter_by(status=status)
        return q.order_by(Association.created_at.desc()).all()

    @staticmethod
    def get_association(association_id: int):
        return Association.query.get(association_id)
