# app/routes/student_routes.py
# This file is intentionally minimal — student logic lives in event_routes.py
# and is imported from there using Blueprint splitting for clarity.

# The student_bp Blueprint is defined inside app/routes/event_routes.py
# and imported here for re-export to the app factory.
from app.routes.event_routes import student_bp
