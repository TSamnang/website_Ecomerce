from datetime import datetime
from extensions import db


class ErrorLog(db.Model):
    __tablename__ = 'errorlog'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.String(50), nullable=True)
    username = db.Column(db.String(100), nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    endpoint = db.Column(db.String(255), nullable=True)
    method = db.Column(db.String(10), nullable=True)
    status_code = db.Column(db.Integer, default=429)
    error_type = db.Column(db.String(100), default='Rate Limit Exceeded')
    description = db.Column(db.Text, nullable=True)
    user_agent = db.Column(db.String(500), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def __repr__(self):
        return f"<ErrorLog {self.id}: {self.error_type} ({self.status_code}) user={self.user_id} ({self.username})>"

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id or 'Guest',
            'username': self.username or '',
            'ip_address': self.ip_address or 'Unknown',
            'endpoint': self.endpoint or '/',
            'method': self.method or 'GET',
            'status_code': self.status_code or 429,
            'error_type': self.error_type or 'Rate Limit Exceeded',
            'description': self.description or '',
            'user_agent': self.user_agent or 'Unknown',
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else ''
        }
