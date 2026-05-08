# app/models/__init__.py
# Import all models so SQLAlchemy knows about them when db.create_all() is called.

from app.models.user import User, Student, AssociationRepresentative, Administrator
from app.models.models import (
    Association,
    Event,
    EventRegistration,
    Waitlist,
    Attendance,
    Notification,
    Feedback,
)
