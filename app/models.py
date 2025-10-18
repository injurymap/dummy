from app import db
from datetime import datetime
from app.schemas import ReferralStatus, AppointmentStatus
import json

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)

    def __repr__(self):
        return "<User %r>" % self.username
    
    event_logs = db.relationship("EventLog", back_populates="user")
    event_logs_query = db.relationship(
        "EventLog",
        back_populates="user_query",
        uselist=True,
        viewonly=True,
    )


class PaymentGuarantee(db.Model):
    __tablename__ = "payment_guarantees"
    id = db.Column(db.Integer, primary_key=True)
    ref_id = db.Column(db.String(124), unique=True, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)

    first_name = db.Column(db.String(124))
    last_name = db.Column(db.String(124))
    cell_phone_number = db.Column(db.String(124))
    email = db.Column(db.String(124))


class Referral(db.Model):
    __tablename__ = "referrals"
    id = db.Column(db.Integer, primary_key=True)
    referral_code = db.Column(db.String(124), unique=True, nullable = False, index=True)
    partner_name = db.Column(db.String(124), nullable = False, index=True)    # id
    patient_email = db.Column(db.String(124), nullable = False, index=True) # id

    status = db.Column(db.String(30), nullable = False, default=ReferralStatus.ACTIVE.value)
    valid_from = db.Column(db.DateTime)
    valid_to = db.Column(db.DateTime)
    notes = db.Column(db.String(256))   # Not sure if String is enough, maybe Text()
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<Referral {self.referral_code} for {self.patient_email}>"
    

class Appointment(db.Model):
    __tablename__ = "appointments"
    id = db.Column(db.Integer, primary_key=True)
    referral_id = db.Column(db.Integer, db.ForeignKey("referrals.id"), nullable = False, index=True) # Allowed many appointments per referral code. 
    start_at = db.Column(db.DateTime, nullable = False, index=True)
    end_at = db.Column(db.DateTime)

    status = db.Column(db.String(30), nullable = False, default=AppointmentStatus.SCHEDULED.value)
    created_by = db.Column(db.String(30), nullable = False)  # Entity who created the appointment (patient, partner, staff)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Two-way relationship to easily access the referral from an appointment and vice versa
    referral = db.relationship("Referral", backref="appointments") 

    __table_args__ = (
        # Unique constraint (prevents exact duplicates)
        db.UniqueConstraint('referral_id', 'start_at', name='_referral_start_uc'),
    )

    def __repr__(self):
        return f"<Appointment {self.id} on {self.start_at.isoformat()}>"

class EventLog(db.Model):
    __tablename__ = "event_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    param = db.Column(db.String(64), index=True)
    value = db.Column(db.Text())

    user = db.relationship("User", back_populates="event_logs")
    user_query = db.relationship(
        "User",
        back_populates="event_logs_query",
        uselist=True,
        viewonly=True,
    )

    @staticmethod
    def log(user_id, param, value=None):
        if isinstance(value, dict):
            value = json.dumps(value)
        if isinstance(user_id, list):
            for u_id in user_id:
                log = EventLog(user_id=u_id, param=param, value=value)
                db.session.add(log)
        else:
            log = EventLog(user_id=user_id, param=param, value=value)
            db.session.add(log)
        db.session.commit()
