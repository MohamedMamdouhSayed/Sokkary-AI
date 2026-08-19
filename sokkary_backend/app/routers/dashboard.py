from datetime import datetime, date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import models, schemas
from app.database import get_db
from app.deps import require_role
from app.routers.tracking import _compute_trends, _adherence_pct

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _reminder_out(reminder: models.Reminder, completed_today: bool) -> schemas.ReminderOut:
    return schemas.ReminderOut(
        id=reminder.id,
        title=reminder.title,
        reminder_type=reminder.reminder_type,
        time_of_day=reminder.time_of_day,
        is_active=reminder.is_active,
        completed_today=completed_today,
    )


def _patient_notifications(db: Session, patient_id: str) -> list[schemas.DashboardNotification]:
    notifications: list[schemas.DashboardNotification] = []
    open_esc = db.query(models.EscalationEvent).filter(
        models.EscalationEvent.patient_id == patient_id,
        models.EscalationEvent.status == models.EscalationStatus.open,
    ).order_by(models.EscalationEvent.created_at.desc()).limit(5).all()
    for e in open_esc:
        notifications.append(schemas.DashboardNotification(
            id=e.id,
            title="Case needs review" if e.reason != models.InternalClass.emergency else "Emergency alert",
            body=f"Escalation flagged as {e.reason.value}",
            severity="emergency" if e.reason == models.InternalClass.emergency else "concern",
            created_at=e.created_at,
        ))
    return notifications


@router.get("/patient", response_model=schemas.PatientDashboardOut)
def patient_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    profile = db.query(models.PatientProfile).filter(
        models.PatientProfile.user_id == current_user.id
    ).first()

    reminders = db.query(models.Reminder).filter(
        models.Reminder.patient_id == current_user.id,
        models.Reminder.is_active == True,  # noqa: E712
    ).all()
    today = date.today().isoformat()
    done_ids = {
        log.reminder_id for log in db.query(models.ReminderLog).filter(
            models.ReminderLog.patient_id == current_user.id,
            models.ReminderLog.log_date == today,
        ).all()
    }
    reminder_out = [_reminder_out(r, r.id in done_ids) for r in reminders]

    convs = (
        db.query(models.Conversation)
        .filter(models.Conversation.patient_id == current_user.id)
        .order_by(models.Conversation.updated_at.desc())
        .limit(5)
        .all()
    )
    conversations = []
    for conv in convs:
        count = db.query(func.count(models.Message.id)).filter(
            models.Message.conversation_id == conv.id
        ).scalar() or 0
        conversations.append(schemas.ConversationOut(
            id=conv.id, title=conv.title, created_at=conv.created_at,
            updated_at=conv.updated_at, message_count=count,
        ))

    open_count = db.query(models.EscalationEvent).filter(
        models.EscalationEvent.patient_id == current_user.id,
        models.EscalationEvent.status == models.EscalationStatus.open,
    ).count()

    return schemas.PatientDashboardOut(
        profile=profile,
        health_overview=_compute_trends(db, current_user.id, days=14),
        upcoming_appointments=[r for r in reminder_out if r.reminder_type == models.ReminderType.appointment],
        medication_reminders=[r for r in reminder_out if r.reminder_type == models.ReminderType.medication],
        latest_conversations=conversations,
        notifications=_patient_notifications(db, current_user.id),
        open_escalations=open_count,
        adherence_pct=_adherence_pct(db, current_user.id),
    )


@router.get("/doctor", response_model=schemas.DoctorDashboardOut)
def doctor_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.doctor)),
):
    links = db.query(models.DoctorLink).filter(
        models.DoctorLink.doctor_id == current_user.id
    ).all()
    patient_ids = [link.patient_id for link in links]

    patients: list[schemas.LinkedPatientOut] = []
    for link in links:
        patient = db.query(models.User).filter(models.User.id == link.patient_id).first()
        profile = db.query(models.PatientProfile).filter(
            models.PatientProfile.user_id == link.patient_id
        ).first()
        open_count = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id == link.patient_id,
            models.EscalationEvent.status == models.EscalationStatus.open,
        ).count()
        patients.append(schemas.LinkedPatientOut(
            patient_id=link.patient_id,
            full_name=patient.full_name if patient else "Unknown",
            diabetes_type=profile.diabetes_type if profile else None,
            open_escalations=open_count,
        ))

    escalations: list[models.EscalationEvent] = []
    if patient_ids:
        escalations = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id.in_(patient_ids)
        ).order_by(models.EscalationEvent.created_at.desc()).limit(10).all()

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    open_count = sum(1 for e in escalations if e.status == models.EscalationStatus.open) if escalations else 0
    if patient_ids:
        open_count = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id.in_(patient_ids),
            models.EscalationEvent.status == models.EscalationStatus.open,
        ).count()
        reviewed_count = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id.in_(patient_ids),
            models.EscalationEvent.status == models.EscalationStatus.reviewed,
        ).count()
        today_count = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id.in_(patient_ids),
            models.EscalationEvent.created_at >= today_start,
        ).count()
    else:
        reviewed_count = 0
        today_count = 0

    notifications = [
        schemas.DashboardNotification(
            id=e.id,
            title="Open escalation",
            body=f"Patient case flagged: {e.reason.value}",
            severity="emergency" if e.reason == models.InternalClass.emergency else "concern",
            created_at=e.created_at,
        )
        for e in escalations if e.status == models.EscalationStatus.open
    ][:5]

    return schemas.DoctorDashboardOut(
        stats=schemas.DoctorDashboardStats(
            total_patients=len(patients),
            open_escalations=open_count,
            reviewed_escalations=reviewed_count,
            today_escalations=today_count,
        ),
        patients=patients,
        recent_escalations=escalations,
        notifications=notifications,
    )


@router.get("/caregiver", response_model=schemas.CaregiverDashboardOut)
def caregiver_dashboard(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.caregiver)),
):
    links = db.query(models.CaregiverLink).filter(
        models.CaregiverLink.caregiver_email == current_user.email,
    ).all()

    assigned: list[schemas.CaregiverPatientOut] = []
    patient_ids: list[str] = []
    for link in links:
        patient_ids.append(link.patient_id)
        patient = db.query(models.User).filter(models.User.id == link.patient_id).first()
        profile = db.query(models.PatientProfile).filter(
            models.PatientProfile.user_id == link.patient_id
        ).first()
        latest_reading = (
            db.query(models.GlucoseReading)
            .filter(models.GlucoseReading.patient_id == link.patient_id)
            .order_by(models.GlucoseReading.recorded_at.desc())
            .first()
        )
        open_alerts = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id == link.patient_id,
            models.EscalationEvent.status == models.EscalationStatus.open,
        ).count()
        active_reminders = db.query(models.Reminder).filter(
            models.Reminder.patient_id == link.patient_id,
            models.Reminder.is_active == True,  # noqa: E712
        ).count()
        assigned.append(schemas.CaregiverPatientOut(
            patient_id=link.patient_id,
            full_name=patient.full_name if patient else "Unknown",
            diabetes_type=profile.diabetes_type if profile else None,
            permission_level=link.permission_level,
            latest_glucose=latest_reading.value_mgdl if latest_reading else None,
            open_alerts=open_alerts,
            active_reminders=active_reminders,
        ))

    alerts: list[models.EscalationEvent] = []
    if patient_ids:
        emergency_links = [l.patient_id for l in links if l.permission_level == models.CaregiverPermission.emergency_contact]
        if emergency_links:
            alerts = db.query(models.EscalationEvent).filter(
                models.EscalationEvent.patient_id.in_(emergency_links),
                models.EscalationEvent.reason == models.InternalClass.emergency,
            ).order_by(models.EscalationEvent.created_at.desc()).limit(10).all()

    notifications = [
        schemas.DashboardNotification(
            id=a.id,
            title="Emergency alert",
            body=f"Patient requires attention — {a.reason.value}",
            severity="emergency",
            created_at=a.created_at,
        )
        for a in alerts if a.status == models.EscalationStatus.open
    ]

    return schemas.CaregiverDashboardOut(
        assigned_patients=assigned,
        alerts=alerts,
        notifications=notifications,
    )
