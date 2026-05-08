from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_required, current_user
from werkzeug.security import generate_password_hash
from datetime import datetime

app = Flask(_name_)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///university_events.db'
app.config['SECRET_KEY'] = 'dev-secret-key'

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# MODELS - defined BEFORE they're used
class User(db.Model, UserMixin):
    _tablename_ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    user_type = db.Column(db.String(50), nullable=False)
    
    _mapper_args_ = {'polymorphic_on': user_type, 'polymorphic_identity': 'user'}

class Association(db.Model):
    _tablename_ = 'associations'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

class Student(User):
    _tablename_ = 'student'
    id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    student_id = db.Column(db.String(20), unique=True)
    _mapper_args_ = {'polymorphic_identity': 'student'}

class AssociationRepresentative(User):
    _tablename_ = 'association_representative'
    id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    association_id = db.Column(db.Integer, db.ForeignKey('associations.id'))
    _mapper_args_ = {'polymorphic_identity': 'association_representative'}

class Administrator(User):
    _tablename_ = 'administrator'
    id = db.Column(db.Integer, db.ForeignKey('user.id'), primary_key=True)
    _mapper_args_ = {'polymorphic_identity': 'administrator'}

class Event(db.Model):
    _tablename_ = 'event'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    association_id = db.Column(db.Integer, db.ForeignKey('associations.id'))
    status = db.Column(db.String(20), default='draft')

class Registration(db.Model):
    _tablename_ = 'registration'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ROUTES
@app.route('/')
def index():
    return "Server is running"

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.user_type != 'administrator':
        return "Unauthorized", 403
    stats = {
        'users': User.query.count(),
        'events': Event.query.count()
    }
    return f"<h1>Dashboard</h1>Users: {stats['users']}, Events: {stats['events']}"

if _name_ == '_main_':
    with app.app_context():
        db.create_all()
        if not Administrator.query.filter_by(email='admin@university.edu').first():
            admin = Administrator(
                name='admin',
                email='admin@university.edu',
                password=generate_password_hash('Admin@1234')
            )
            db.session.add(admin)
            db.session.commit()
            print("Admin created: admin@university.edu / Admin@1234")
    app.run(debug=True)