from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')  # 'admin' or 'user'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    tenders = db.relationship('Tender', backref='author', lazy=True)
    bookmarks = db.relationship('Bookmark', backref='user', lazy=True, cascade="all, delete-orphan")
    analyses = db.relationship('AIAnalysis', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class Tender(db.Model):
    __tablename__ = 'tenders'

    id = db.Column(db.Integer, primary_key=True)
    reference_number = db.Column(db.String(50), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    department = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    organization = db.Column(db.String(200), nullable=True)
    location = db.Column(db.String(100), nullable=True)
    tender_value = db.Column(db.Float, nullable=True)
    publishing_date = db.Column(db.Date, nullable=True)
    closing_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(30), nullable=False, default='New')  # New, Under Review, Shortlisted, Rejected, Applied, Closed
    source = db.Column(db.String(200), nullable=True)
    document_url = db.Column(db.String(300), nullable=True)
    keywords = db.Column(db.String(300), nullable=True)
    
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    bookmarks = db.relationship('Bookmark', backref='tender', lazy=True, cascade="all, delete-orphan")
    analyses = db.relationship('AIAnalysis', backref='tender', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Tender {self.reference_number}>'


class Bookmark(db.Model):
    __tablename__ = 'bookmarks'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    tender_id = db.Column(db.Integer, db.ForeignKey('tenders.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('user_id', 'tender_id', name='unique_user_tender_bookmark'),)

    def __repr__(self):
        return f'<Bookmark User:{self.user_id} Tender:{self.tender_id}>'


class AIAnalysis(db.Model):
    __tablename__ = 'ai_analyses'

    id = db.Column(db.Integer, primary_key=True)
    tender_id = db.Column(db.Integer, db.ForeignKey('tenders.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    analysis_text = db.Column(db.Text, nullable=False)
    relevance_score = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<AIAnalysis Tender:{self.tender_id}>'