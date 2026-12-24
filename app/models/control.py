"""Additional records, created alongside the original schema."""
from datetime import datetime
from app.extensions import db


class Verification(db.Model):
    __tablename__ = 'reader_verifications'
    member_id = db.Column(db.Integer, db.ForeignKey('members.id'), primary_key=True)
    checked_on = db.Column(db.Date, nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    member = db.relationship('Member', backref=db.backref('verification', uselist=False, cascade='all, delete-orphan'))


class Receipt(db.Model):
    __tablename__ = 'fine_receipts'
    loan_id = db.Column(db.Integer, db.ForeignKey('loans.id'), primary_key=True)
    method = db.Column(db.String(12), nullable=False)
    reference = db.Column(db.String(80), unique=True)
    amount = db.Column(db.Integer, nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    loan = db.relationship('Loan', backref=db.backref('receipt', uselist=False))


class Notice(db.Model):
    __tablename__ = 'collection_notices'
    id = db.Column(db.Integer, primary_key=True)
    loan_id = db.Column(db.Integer, db.ForeignKey('loans.id'), nullable=False)
    stage = db.Column(db.String(40), nullable=False)
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('loan_id', 'stage'),)
