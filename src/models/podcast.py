from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class PodcastMapping(db.Model):
    __tablename__ = 'podcast_mappings'
    
    id = db.Column(db.Integer, primary_key=True)
    language = db.Column(db.String(10), unique=True, nullable=False)
    podcast_link = db.Column(db.String(500), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<PodcastMapping {self.language}: {self.podcast_link}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'language': self.language,
            'podcast_link': self.podcast_link,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class RedirectLog(db.Model):
    __tablename__ = 'redirect_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    original_language = db.Column(db.String(10), nullable=False)
    final_language = db.Column(db.String(10), nullable=False)
    podcast_link = db.Column(db.String(500), nullable=False)
    fallback_used = db.Column(db.String(100), nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<RedirectLog {self.original_language} -> {self.final_language}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'original_language': self.original_language,
            'final_language': self.final_language,
            'podcast_link': self.podcast_link,
            'fallback_used': self.fallback_used,
            'user_agent': self.user_agent,
            'ip_address': self.ip_address,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None
        }

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(120), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<User {self.username}>'

