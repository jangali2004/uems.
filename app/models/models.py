# =============================================================================
# app/models/association.py — Association Model
# =============================================================================
# MVC: Model layer
# Agile Sprint 2: Association Management
# =============================================================================

from app.extensions import db
from datetime import datetime


class Association(db.Model):
    """
    Represents a student association or club.
    Must be approved by an Admin before it can create events.

    OOP — Encapsulation: status transitions are controlled via methods.
    """
    __tablename__ = 'associations'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    logo_url = db.Column(db.String(255), nullable=True)

    status = db.Column(
        db.Enum('pending', 'approved', 'rejected', name='assoc_status'),
        default='pending',
        nullable=False,
    )

    # Who submitted and who approved
    submitted_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    events = db.relationship('Event', backref='association', lazy='dynamic')
    members = db.relationship(
        'AssociationRepresentative',
        backref='association',
        lazy='dynamic',
        foreign_keys='AssociationRepresentative.association_id',
    )

    # OOP — Encapsulation: status management
    def approve(self, admin_id: int) -> None:
        self.status = 'approved'
        self.approved_by = admin_id
        self.approved_at = datetime.utcnow()

    def reject(self) -> None:
        self.status = 'rejected'

    @property
    def is_approved(self) -> bool:
        return self.status == 'approved'

    def __repr__(self):
        return f'<Association {self.name} [{self.status}]>'


# =============================================================================
# app/models/event.py — Event Model
# =============================================================================
# Agile Sprint 3: Event Management
# =============================================================================

class Event(db.Model):
    """
    Represents a university event created by an association.
    Must be approved by Admin before students can see it.

    OOP — Encapsulation: capacity checks, status transitions via methods.
    """
    __tablename__ = 'events'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    location = db.Column(db.String(200), nullable=True)
    category = db.Column(db.String(100), nullable=True)
    banner_url = db.Column(db.String(255), nullable=True)

    # Timing
    start_datetime = db.Column(db.DateTime, nullable=False)
    end_datetime = db.Column(db.DateTime, nullable=False)
    registration_deadline = db.Column(db.DateTime, nullable=True)

    # Capacity
    max_participants = db.Column(db.Integer, nullable=True)

    # Workflow status
    status = db.Column(
        db.Enum('draft', 'pending', 'approved', 'rejected', 'cancelled', name='event_status'),
        default='draft',
        nullable=False,
    )

    # Foreign keys
    association_id = db.Column(db.Integer, db.ForeignKey('associations.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    registrations = db.relationship('EventRegistration', backref='event', lazy='dynamic')
    waitlist = db.relationship('Waitlist', backref='event', lazy='dynamic')
    attendance_records = db.relationship('Attendance', backref='event', lazy='dynamic')
    feedback_records = db.relationship('Feedback', backref='event', lazy='dynamic')

    # ---- OOP Encapsulation: business-rule helpers ----
    @property
    def registered_count(self) -> int:
        return self.registrations.filter_by(status='confirmed').count()

    @property
    def is_full(self) -> bool:
        if self.max_participants is None:
            return False
        return self.registered_count >= self.max_participants

    @property
    def spots_remaining(self) -> int:
        if self.max_participants is None:
            return 9999
        return max(0, self.max_participants - self.registered_count)

    @property
    def is_registration_open(self) -> bool:
        from datetime import datetime
        now = datetime.utcnow()
        if self.registration_deadline and now > self.registration_deadline:
            return False
        return self.status == 'approved' and now < self.start_datetime

    @property
    def has_ended(self) -> bool:
        return datetime.utcnow() > self.end_datetime

    def approve(self, admin_id: int) -> None:
        self.status = 'approved'
        self.approved_by = admin_id
        self.approved_at = datetime.utcnow()

    def reject(self) -> None:
        self.status = 'rejected'

    def __repr__(self):
        return f'<Event {self.title} [{self.status}]>'


# =============================================================================
# app/models/registration.py — EventRegistration & Waitlist Models
# =============================================================================
# Agile Sprint 4: Registration & Waitlist
# =============================================================================

class EventRegistration(db.Model):
    """
    Records a student's confirmed registration for an event.
    Each (student, event) pair is unique — no duplicate registrations.
    """
    __tablename__ = 'registrations'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)

    status = db.Column(
        db.Enum('confirmed', 'cancelled', name='reg_status'),
        default='confirmed',
        nullable=False,
    )

    # QR code path for attendance check-in (Sprint 6)
    qr_code_path = db.Column(db.String(255), nullable=True)

    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Unique constraint: a student can register only once per event
    __table_args__ = (
        db.UniqueConstraint('student_id', 'event_id', name='uq_student_event'),
    )

    def __repr__(self):
        return f'<Registration student={self.student_id} event={self.event_id}>'


class Waitlist(db.Model):
    """
    Holds students who tried to register after the event was full.
    They are promoted automatically when a confirmed spot opens.
    """
    __tablename__ = 'waitlists'

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)

    position = db.Column(db.Integer, nullable=False)  # Queue position (1 = next up)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('student_id', 'event_id', name='uq_waitlist_student_event'),
    )

    def __repr__(self):
        return f'<Waitlist pos={self.position} student={self.student_id} event={self.event_id}>'


# =============================================================================
# app/models/attendance.py — Attendance Model
# =============================================================================
# Agile Sprint 6: QR Attendance & Feedback
# =============================================================================

class Attendance(db.Model):
    """
    Records actual physical attendance, triggered by QR code scan.
    """
    __tablename__ = 'attendance'

    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.Integer, db.ForeignKey('registrations.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)

    checked_in_at = db.Column(db.DateTime, default=datetime.utcnow)
    check_in_method = db.Column(db.String(50), default='qr_code')

    # Each student can only check in once per event
    __table_args__ = (
        db.UniqueConstraint('student_id', 'event_id', name='uq_attendance'),
    )


# =============================================================================
# app/models/notification.py — Notification Model
# =============================================================================
# Agile Sprint 5 / Sprint 6: Notifications
# =============================================================================

class Notification(db.Model):
    """
    In-app notification sent to a user about registrations, event updates, etc.
    """
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(
        db.Enum('info', 'success', 'warning', 'error', name='notif_type'),
        default='info',
    )
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def mark_read(self):
        self.is_read = True


# =============================================================================
# app/models/feedback.py — Feedback Model
# =============================================================================
# Agile Sprint 6: Feedback
# =============================================================================

class Feedback(db.Model):
    """
    Post-event feedback submitted by students who attended.
    Only allowed after the event has ended.
    """
    __tablename__ = 'feedback'

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)

    rating = db.Column(db.Integer, nullable=False)   # 1-5
    comment = db.Column(db.Text, nullable=True)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('student_id', 'event_id', name='uq_feedback'),
    )
