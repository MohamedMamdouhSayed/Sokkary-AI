"""
Patient Platform: Glucose Log, Meals, Trends, Patterns, Reminders, Reports.

Deliberately its own module, separate from chat.py. This is the
"Patient Platform" half of the architecture; it never imports from
services/rag_interface.py or services/decision_engine.py, and the chat
pipeline never imports from here. The two halves only ever meet at the
Doctor Dashboard, which reads a summary assembled from both.
"""

from datetime import datetime, timedelta, date
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import require_role

router = APIRouter(tags=["tracking"])

TARGET_LOW = 70
TARGET_HIGH = 180


# ---------------------------------------------------------------------------
# Glucose log
# ---------------------------------------------------------------------------

@router.post("/tracking/glucose", response_model=schemas.GlucoseReadingOut)
def add_glucose_reading(
    payload: schemas.GlucoseReadingIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    reading = models.GlucoseReading(
        patient_id=current_user.id,
        value_mgdl=payload.value_mgdl,
        reading_type=payload.reading_type,
        note=payload.note,
        recorded_at=payload.recorded_at or datetime.utcnow(),
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


@router.get("/tracking/glucose", response_model=list[schemas.GlucoseReadingOut])
def list_glucose_readings(
    days: int = 14,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    since = datetime.utcnow() - timedelta(days=days)
    return (
        db.query(models.GlucoseReading)
        .filter(models.GlucoseReading.patient_id == current_user.id, models.GlucoseReading.recorded_at >= since)
        .order_by(models.GlucoseReading.recorded_at.desc())
        .all()
    )


# ---------------------------------------------------------------------------
# Meals
# ---------------------------------------------------------------------------

@router.post("/tracking/meals", response_model=schemas.MealOut)
def add_meal(
    payload: schemas.MealIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    meal = models.Meal(
        patient_id=current_user.id,
        description=payload.description,
        carbs_g=payload.carbs_g,
        meal_type=payload.meal_type,
        logged_at=payload.logged_at or datetime.utcnow(),
    )
    db.add(meal)
    db.commit()
    db.refresh(meal)
    return meal


@router.get("/tracking/meals", response_model=list[schemas.MealOut])
def list_meals(
    days: int = 14,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    since = datetime.utcnow() - timedelta(days=days)
    return (
        db.query(models.Meal)
        .filter(models.Meal.patient_id == current_user.id, models.Meal.logged_at >= since)
        .order_by(models.Meal.logged_at.desc())
        .all()
    )


# ---------------------------------------------------------------------------
# Trends — pure aggregation over GlucoseReading, no interpretation
# ---------------------------------------------------------------------------

def _compute_trends(db: Session, patient_id: str, days: int) -> schemas.TrendsOut:
    since = datetime.utcnow() - timedelta(days=days)
    readings = (
        db.query(models.GlucoseReading)
        .filter(models.GlucoseReading.patient_id == patient_id, models.GlucoseReading.recorded_at >= since)
        .order_by(models.GlucoseReading.recorded_at)
        .all()
    )
    if not readings:
        return schemas.TrendsOut(period_days=days, reading_count=0)

    values = [r.value_mgdl for r in readings]
    in_range = sum(1 for v in values if TARGET_LOW <= v <= TARGET_HIGH)
    low = sum(1 for v in values if v < TARGET_LOW)
    high = sum(1 for v in values if v > TARGET_HIGH)

    by_day = defaultdict(list)
    for r in readings:
        by_day[r.recorded_at.date().isoformat()].append(r.value_mgdl)
    daily_averages = [
        {"date": d, "average": round(sum(vs) / len(vs), 1)}
        for d, vs in sorted(by_day.items())
    ]

    return schemas.TrendsOut(
        period_days=days,
        reading_count=len(values),
        average_mgdl=round(sum(values) / len(values), 1),
        min_mgdl=min(values),
        max_mgdl=max(values),
        in_range_pct=round(100 * in_range / len(values), 1),
        low_count=low,
        high_count=high,
        daily_averages=daily_averages,
    )


@router.get("/tracking/trends", response_model=schemas.TrendsOut)
def get_trends(
    days: int = 14,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    return _compute_trends(db, current_user.id, days)


# ---------------------------------------------------------------------------
# Patterns — a handful of rule-based, explainable insights. Deliberately NOT
# routed through the RAG/LLM: these are arithmetic observations over the
# patient's own numbers, not clinical guidance, so they don't need
# citations or safety classification. Distinct from Trends: Trends is raw
# numbers, Patterns is "what those numbers suggest you might want to look at".
# ---------------------------------------------------------------------------

def _compute_patterns(db: Session, patient_id: str) -> list[schemas.PatternInsight]:
    since = datetime.utcnow() - timedelta(days=14)
    readings = (
        db.query(models.GlucoseReading)
        .filter(models.GlucoseReading.patient_id == patient_id, models.GlucoseReading.recorded_at >= since)
        .all()
    )
    insights: list[schemas.PatternInsight] = []
    if len(readings) < 3:
        insights.append(schemas.PatternInsight(
            title="Not enough data yet",
            detail="Log a few more glucose readings to start seeing patterns.",
            severity="info",
        ))
        return insights

    post_meal = [r.value_mgdl for r in readings if r.reading_type == models.GlucoseReadingType.post_meal]
    fasting = [r.value_mgdl for r in readings if r.reading_type == models.GlucoseReadingType.fasting]

    if post_meal and sum(post_meal) / len(post_meal) > TARGET_HIGH:
        insights.append(schemas.PatternInsight(
            title="Post-meal readings trending high",
            detail=f"Average post-meal reading over the last 14 days is {round(sum(post_meal)/len(post_meal))} mg/dL, above the 180 mg/dL target.",
            severity="concern",
        ))
    if fasting and sum(fasting) / len(fasting) < TARGET_LOW:
        insights.append(schemas.PatternInsight(
            title="Fasting readings trending low",
            detail=f"Average fasting reading is {round(sum(fasting)/len(fasting))} mg/dL, below the 70 mg/dL target.",
            severity="concern",
        ))
    lows = [r for r in readings if r.value_mgdl < TARGET_LOW]
    if len(lows) >= 3:
        insights.append(schemas.PatternInsight(
            title="Repeated low readings",
            detail=f"{len(lows)} readings below 70 mg/dL in the last 14 days — worth mentioning to your doctor.",
            severity="notice",
        ))
    if not insights:
        insights.append(schemas.PatternInsight(
            title="Readings look stable",
            detail="No concerning patterns detected in the last 14 days.",
            severity="info",
        ))
    return insights


@router.get("/tracking/patterns", response_model=schemas.PatternsOut)
def get_patterns(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    return schemas.PatternsOut(insights=_compute_patterns(db, current_user.id))


# ---------------------------------------------------------------------------
# Reminders
# ---------------------------------------------------------------------------

def _today() -> str:
    return date.today().isoformat()


@router.post("/tracking/reminders", response_model=schemas.ReminderOut)
def add_reminder(
    payload: schemas.ReminderIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    reminder = models.Reminder(
        patient_id=current_user.id, title=payload.title,
        reminder_type=payload.reminder_type, time_of_day=payload.time_of_day,
    )
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return schemas.ReminderOut(**reminder.__dict__, completed_today=False)


@router.get("/tracking/reminders", response_model=list[schemas.ReminderOut])
def list_reminders(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    reminders = db.query(models.Reminder).filter(models.Reminder.patient_id == current_user.id).all()
    today = _today()
    done_ids = {
        log.reminder_id for log in db.query(models.ReminderLog).filter(
            models.ReminderLog.patient_id == current_user.id, models.ReminderLog.log_date == today
        ).all()
    }
    return [
        schemas.ReminderOut(**r.__dict__, completed_today=r.id in done_ids)
        for r in reminders
    ]


@router.post("/tracking/reminders/{reminder_id}/toggle-active", response_model=schemas.ReminderOut)
def toggle_reminder_active(
    reminder_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    reminder = db.query(models.Reminder).filter(
        models.Reminder.id == reminder_id, models.Reminder.patient_id == current_user.id
    ).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")
    reminder.is_active = not reminder.is_active
    db.commit()
    db.refresh(reminder)
    today = _today()
    done = db.query(models.ReminderLog).filter(
        models.ReminderLog.reminder_id == reminder.id, models.ReminderLog.log_date == today
    ).first()
    return schemas.ReminderOut(**reminder.__dict__, completed_today=bool(done))


@router.post("/tracking/reminders/{reminder_id}/confirm", response_model=schemas.ReminderOut)
def confirm_reminder_today(
    reminder_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    reminder = db.query(models.Reminder).filter(
        models.Reminder.id == reminder_id, models.Reminder.patient_id == current_user.id
    ).first()
    if not reminder:
        raise HTTPException(status_code=404, detail="Reminder not found")

    today = _today()
    existing = db.query(models.ReminderLog).filter(
        models.ReminderLog.reminder_id == reminder.id, models.ReminderLog.log_date == today
    ).first()
    if not existing:
        db.add(models.ReminderLog(reminder_id=reminder.id, patient_id=current_user.id, log_date=today))
        db.commit()
    return schemas.ReminderOut(**reminder.__dict__, completed_today=True)


# ---------------------------------------------------------------------------
# Reports — assembles Trends + Patterns + escalation counts + adherence.
# This is the one place that legitimately reads across both halves of the
# architecture (Patient Platform data + RAG-derived escalation history),
# because a report is inherently a cross-cutting summary. It still doesn't
# reach into RAG internals — only the already-persisted EscalationEvent rows.
# ---------------------------------------------------------------------------

def _adherence_pct(db: Session, patient_id: str, days: int = 7) -> float | None:
    reminders = db.query(models.Reminder).filter(
        models.Reminder.patient_id == patient_id, models.Reminder.is_active == True,  # noqa: E712
    ).all()
    if not reminders:
        return None
    since = date.today() - timedelta(days=days)
    expected = len(reminders) * days
    completed = db.query(models.ReminderLog).filter(
        models.ReminderLog.patient_id == patient_id,
        models.ReminderLog.log_date >= since.isoformat(),
    ).count()
    return round(100 * min(completed, expected) / expected, 1) if expected else None


def _build_report(db: Session, patient_id: str) -> schemas.ReportOut:
    profile = db.query(models.PatientProfile).filter(models.PatientProfile.user_id == patient_id).first()
    trends = _compute_trends(db, patient_id, days=14)
    patterns = _compute_patterns(db, patient_id)
    escalations = db.query(models.EscalationEvent).filter(models.EscalationEvent.patient_id == patient_id).all()
    open_count = sum(1 for e in escalations if e.status == models.EscalationStatus.open)

    return schemas.ReportOut(
        generated_at=datetime.utcnow(),
        diabetes_type=profile.diabetes_type.value if profile else None,
        trends=trends,
        adherence_pct=_adherence_pct(db, patient_id),
        open_escalations=open_count,
        total_escalations=len(escalations),
        recent_patterns=patterns,
    )


@router.get("/tracking/report", response_model=schemas.ReportOut)
def get_my_report(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    return _build_report(db, current_user.id)
