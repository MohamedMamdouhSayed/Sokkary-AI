import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Enum, Text, JSON
)
from sqlalchemy.orm import relationship

from app.database import Base


def gen_id() -> str:
    return uuid.uuid4().hex


# ---------------------------------------------------------------------------
# Enums — mirrored 1:1 from the proposal so the API never drifts from the doc
# ---------------------------------------------------------------------------

class UserRole(str, enum.Enum):
    patient = "patient"
    doctor = "doctor"
    caregiver = "caregiver"
    admin = "admin"
    super_admin = "super_admin"


class DiabetesType(str, enum.Enum):
    type_1 = "Type_1"
    type_2 = "Type_2"


class AgeGroup(str, enum.Enum):
    pediatric = "Pediatric"
    adult = "Adult"


class TreatmentType(str, enum.Enum):
    insulin = "Insulin"
    oral_medication = "Oral_Medication"
    other = "Other"


class Language(str, enum.Enum):
    egyptian_arabic = "Egyptian_Arabic"
    english = "English"


class InternalClass(str, enum.Enum):
    safe = "Safe"
    medical = "Medical"
    emergency = "Emergency"
    dosage = "Dosage"
    prompt_injection = "Prompt_Injection"
    off_topic = "Off_topic"


class OfficialCategory(str, enum.Enum):
    allowed = "Allowed"
    needs_caution = "Needs_Caution"
    refuse_redirect = "Refuse_Redirect"


class ConfidenceLevel(str, enum.Enum):
    high = "High"
    medium = "Medium"
    low = "Low"
    insufficient_evidence = "Insufficient_Evidence"


class CaregiverPermission(str, enum.Enum):
    monitor_only = "Monitor_only"
    emergency_contact = "Emergency_contact"


class EscalationStatus(str, enum.Enum):
    open = "open"
    reviewed = "reviewed"


# ---------------------------------------------------------------------------
# Core tables
# ---------------------------------------------------------------------------

class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_id)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    patient_profile = relationship(
        "PatientProfile", back_populates="user", uselist=False, cascade="all, delete-orphan",
        foreign_keys="PatientProfile.user_id",
    )


class AuditLog(Base):
    """
    Security and administrative audit trail. Records access, role changes,
    and sensitive actions for compliance and threat analysis.
    """
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    user_email = Column(String, nullable=True)
    user_role = Column(String, nullable=True)
    action = Column(String, nullable=False)
    resource = Column(String, nullable=False)
    status_code = Column(Integer, nullable=False, default=200)
    ip_address = Column(String, nullable=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class SystemSetting(Base):
    """System-wide configuration modifiable by Super Admins."""
    __tablename__ = "system_settings"

    id = Column(String, primary_key=True, default=gen_id)
    key = Column(String, unique=True, nullable=False)
    value = Column(String, nullable=False)
    description = Column(String, nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class PatientProfile(Base):
    """
    Deliberately minimal — a one-time onboarding profile, not a tracking
    system. Every field here feeds a retrieval filter or the safety router;
    nothing decorative gets added (see proposal §4).
    """
    __tablename__ = "patient_profiles"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, unique=True)

    diabetes_type = Column(Enum(DiabetesType), nullable=False)
    age_group = Column(Enum(AgeGroup), nullable=False)
    treatment_type = Column(Enum(TreatmentType), nullable=False)
    preferred_language = Column(Enum(Language), default=Language.egyptian_arabic)

    # Reserved from Day 1 per the proposal's checkpoint plan — cheap to add now,
    # expensive to bolt on later. Left nullable until the linked feature ships.
    doctor_id = Column(String, ForeignKey("users.id"), nullable=True)

    user = relationship("User", back_populates="patient_profile", foreign_keys=[user_id])


class DoctorLink(Base):
    """A doctor <-> patient relationship, powering the read-only Doctor Dashboard."""
    __tablename__ = "doctor_links"

    id = Column(String, primary_key=True, default=gen_id)
    doctor_id = Column(String, ForeignKey("users.id"), nullable=False)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class CaregiverLink(Base):
    """Reuses the two-tier permission model from the original product proposal."""
    __tablename__ = "caregiver_links"

    id = Column(String, primary_key=True, default=gen_id)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    caregiver_email = Column(String, nullable=False)
    caregiver_user_id = Column(String, ForeignKey("users.id"), nullable=True)
    permission_level = Column(Enum(CaregiverPermission), default=CaregiverPermission.monitor_only)
    created_at = Column(DateTime, default=datetime.utcnow)


class Conversation(Base):
    """
    Chat history is a first-class, persistent record — never auto-deleted,
    never just frontend state. `title` is set once, from the first message;
    `updated_at` drives sidebar ordering (most recently active chat first).
    """
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=gen_id)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=True)  # set from the first message, then frozen
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    """
    One patient query + the full structured, cited response — plus the raw
    pipeline trace so Judge Mode can render it live without recomputation.
    """
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=gen_id)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    query_text = Column(Text, nullable=False)

    internal_class = Column(Enum(InternalClass), nullable=False)
    official_category = Column(Enum(OfficialCategory), nullable=False)
    clinical_context = Column(String, nullable=True)  # e.g. "Emergency_Hypoglycemia", inferred not chosen

    recommendation = Column(Text, nullable=True)
    supporting_evidence = Column(JSON, nullable=True)  # list[str]
    citations = Column(JSON, nullable=True)            # list[dict]
    confidence = Column(Enum(ConfidenceLevel), nullable=True)

    is_escalated = Column(Boolean, default=False)
    trace = Column(JSON, nullable=True)  # full Judge Mode pipeline trace

    conversation = relationship("Conversation", back_populates="messages")


class EscalationEvent(Base):
    """
    Populated automatically whenever a message is routed to Needs_Caution.
    This — not new logic — is what the Doctor Dashboard reads from.
    """
    __tablename__ = "escalation_events"

    id = Column(String, primary_key=True, default=gen_id)
    message_id = Column(String, ForeignKey("messages.id"), nullable=False)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    reason = Column(Enum(InternalClass), nullable=False)  # Emergency or Dosage
    status = Column(Enum(EscalationStatus), default=EscalationStatus.open)
    created_at = Column(DateTime, default=datetime.utcnow)


# ---------------------------------------------------------------------------
# Patient Platform tables — Glucose Log, Meals, Reminders.
# Deliberately separate from the RAG/chat tables above: this data feeds
# Trends/Patterns/Reports, but the chat pipeline never reads it directly.
# Keeping that boundary is what keeps the RAG engine swappable in isolation.
# ---------------------------------------------------------------------------

class GlucoseReadingType(str, enum.Enum):
    fasting = "Fasting"
    post_meal = "Post_Meal"
    random = "Random"
    bedtime = "Bedtime"


class MealType(str, enum.Enum):
    breakfast = "Breakfast"
    lunch = "Lunch"
    dinner = "Dinner"
    snack = "Snack"


class ReminderType(str, enum.Enum):
    medication = "Medication"
    glucose_check = "Glucose_Check"
    appointment = "Appointment"


class GlucoseReading(Base):
    __tablename__ = "glucose_readings"

    id = Column(String, primary_key=True, default=gen_id)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    value_mgdl = Column(Integer, nullable=False)
    reading_type = Column(Enum(GlucoseReadingType), nullable=False)
    note = Column(String, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)


class Meal(Base):
    __tablename__ = "meals"

    id = Column(String, primary_key=True, default=gen_id)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    description = Column(String, nullable=False)
    carbs_g = Column(Integer, nullable=True)
    meal_type = Column(Enum(MealType), nullable=False)
    logged_at = Column(DateTime, default=datetime.utcnow)


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(String, primary_key=True, default=gen_id)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String, nullable=False)
    reminder_type = Column(Enum(ReminderType), nullable=False)
    time_of_day = Column(String, nullable=False)  # "HH:MM", client's local time
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ReminderLog(Base):
    """One row per day the patient confirms a reminder — powers the
    adherence percentage in Reports. Created lazily on confirm, not
    pre-populated, so a missed day is simply an absent row."""
    __tablename__ = "reminder_logs"

    id = Column(String, primary_key=True, default=gen_id)
    reminder_id = Column(String, ForeignKey("reminders.id"), nullable=False)
    patient_id = Column(String, ForeignKey("users.id"), nullable=False)
    log_date = Column(String, nullable=False)  # "YYYY-MM-DD", one log per reminder per day
    completed_at = Column(DateTime, default=datetime.utcnow)

