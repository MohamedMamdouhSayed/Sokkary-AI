from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, EmailStr, ConfigDict

from app.models import (
    UserRole, DiabetesType, AgeGroup, TreatmentType, Language,
    InternalClass, OfficialCategory, ConfidenceLevel, CaregiverPermission,
    EscalationStatus, GlucoseReadingType, MealType, ReminderType,
)


# ---------------- Auth ----------------

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole = UserRole.patient


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool = True
    created_at: datetime


class UserRoleUpdateIn(BaseModel):
    role: UserRole


class UserStatusUpdateIn(BaseModel):
    is_active: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[UserOut] = None


# ---------------- Patient profile ----------------

class PatientProfileIn(BaseModel):
    diabetes_type: DiabetesType
    age_group: AgeGroup
    treatment_type: TreatmentType
    preferred_language: Language = Language.egyptian_arabic


class PatientProfileOut(PatientProfileIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: str
    doctor_id: Optional[str] = None


# ---------------- Chat ----------------

class ChatAttachmentIn(BaseModel):
    filename: str
    content_type: str = "application/octet-stream"
    text_content: Optional[str] = None


class ChatQueryIn(BaseModel):
    conversation_id: Optional[str] = None
    message: str = ""
    attachments: Optional[List[ChatAttachmentIn]] = None


class Citation(BaseModel):
    document_name: str
    section_title: str
    page_number: int
    chunk_id: str
    text: str
    similarity_score: Optional[float] = None
    source_url: Optional[str] = None


class RetrievalMetricsOut(BaseModel):
    top_k: int = 5
    retrieved: int = 0
    average_similarity: float = 0.0
    highest_similarity: float = 0.0
    lowest_similarity: float = 0.0
    precision_at_k: float = 0.0
    retrieval_latency_ms: Optional[float] = None
    total_latency_ms: Optional[float] = None


class ChatResponseOut(BaseModel):
    message_id: str
    conversation_id: str
    query: Optional[str] = None
    official_category: OfficialCategory
    internal_class: InternalClass
    clinical_context: Optional[str] = None
    recommendation: Optional[str] = None
    supporting_evidence: Optional[List[str]] = None
    citations: Optional[List[Citation]] = None
    confidence: Optional[ConfidenceLevel] = None
    is_escalated: bool
    retrieval_metrics: Optional[RetrievalMetricsOut] = None
    disclaimer: str = (
        "هذا النظام أداة مساعدة معتمدة على إرشادات رسمية، وليس بديلاً عن "
        "استشارة الطبيب المعالج. القرار العلاجي النهائي دائماً للطبيب."
    )


# ---------------- Conversations (chat history) ----------------

class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


# ---------------- Patient Platform: Glucose, Meals, Reminders ----------------

class GlucoseReadingIn(BaseModel):
    value_mgdl: int
    reading_type: GlucoseReadingType
    note: Optional[str] = None
    recorded_at: Optional[datetime] = None


class GlucoseReadingOut(GlucoseReadingIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    recorded_at: datetime


class MealIn(BaseModel):
    description: str
    carbs_g: Optional[int] = None
    meal_type: MealType
    logged_at: Optional[datetime] = None


class MealOut(MealIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    logged_at: datetime


class TrendsOut(BaseModel):
    period_days: int
    reading_count: int
    average_mgdl: Optional[float] = None
    min_mgdl: Optional[int] = None
    max_mgdl: Optional[int] = None
    in_range_pct: Optional[float] = None
    low_count: int = 0
    high_count: int = 0
    daily_averages: List[dict] = []  # [{ "date": "2026-08-10", "average": 132.5 }, ...]


class PatternInsight(BaseModel):
    title: str
    detail: str
    severity: str  # "info" | "notice" | "concern"


class PatternsOut(BaseModel):
    insights: List[PatternInsight]


class ReminderIn(BaseModel):
    title: str
    reminder_type: ReminderType
    time_of_day: str


class ReminderOut(ReminderIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    is_active: bool
    completed_today: bool = False


class ReportOut(BaseModel):
    generated_at: datetime
    diabetes_type: Optional[str] = None
    trends: TrendsOut
    adherence_pct: Optional[float] = None
    open_escalations: int
    total_escalations: int
    recent_patterns: List[PatternInsight] = []


class ConnectDoctorIn(BaseModel):
    doctor_email: EmailStr


# ---------------- Judge mode ----------------

class TraceStep(BaseModel):
    stage: str
    detail: str


class TraceOut(BaseModel):
    message_id: str
    steps: List[TraceStep]


# ---------------- Doctor dashboard ----------------

class EscalationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    message_id: str
    patient_id: str
    reason: InternalClass
    status: EscalationStatus
    created_at: datetime


class LinkedPatientOut(BaseModel):
    patient_id: str
    full_name: str
    diabetes_type: Optional[DiabetesType] = None
    open_escalations: int


# ---------------- Caregiver ----------------

class CaregiverAddIn(BaseModel):
    caregiver_email: EmailStr
    permission_level: CaregiverPermission = CaregiverPermission.monitor_only


class CaregiverLinkOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    patient_id: str
    caregiver_email: EmailStr
    permission_level: CaregiverPermission


# ---------------- Admin & Security Audit ----------------

class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    user_role: Optional[str] = None
    action: str
    resource: str
    status_code: int
    ip_address: Optional[str] = None
    details: Optional[dict] = None
    created_at: datetime


class AnalyticsOverviewOut(BaseModel):
    total_users: int
    total_patients: int
    total_doctors: int
    total_caregivers: int
    total_admins: int
    total_messages: int
    total_escalations: int
    open_escalations: int
    high_confidence_pct: float
    system_status: str


class KBStatsOut(BaseModel):
    total_chunks: int
    collection_name: str
    persist_directory: str
    embedding_model: str
    documents: List[dict] = []


class SystemSettingIn(BaseModel):
    key: str
    value: str
    description: Optional[str] = None


class SystemSettingOut(SystemSettingIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    updated_at: datetime


# ---------------- Dashboard summaries ----------------

class DashboardNotification(BaseModel):
    id: str
    title: str
    body: str
    severity: str  # info | notice | concern | emergency
    created_at: datetime


class PatientDashboardOut(BaseModel):
    profile: Optional[PatientProfileOut] = None
    health_overview: Optional[TrendsOut] = None
    upcoming_appointments: List[ReminderOut] = []
    medication_reminders: List[ReminderOut] = []
    latest_conversations: List[ConversationOut] = []
    notifications: List[DashboardNotification] = []
    open_escalations: int = 0
    adherence_pct: Optional[float] = None


class DoctorDashboardStats(BaseModel):
    total_patients: int = 0
    open_escalations: int = 0
    reviewed_escalations: int = 0
    today_escalations: int = 0


class DoctorDashboardOut(BaseModel):
    stats: DoctorDashboardStats
    patients: List[LinkedPatientOut] = []
    recent_escalations: List[EscalationOut] = []
    notifications: List[DashboardNotification] = []


class CaregiverPatientOut(BaseModel):
    patient_id: str
    full_name: str
    diabetes_type: Optional[DiabetesType] = None
    permission_level: CaregiverPermission
    latest_glucose: Optional[int] = None
    open_alerts: int = 0
    active_reminders: int = 0


class CaregiverDashboardOut(BaseModel):
    assigned_patients: List[CaregiverPatientOut] = []
    alerts: List[EscalationOut] = []
    notifications: List[DashboardNotification] = []
