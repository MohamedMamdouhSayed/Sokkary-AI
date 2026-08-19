from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import require_role

router = APIRouter(prefix="/caregiver", tags=["caregiver"])


@router.post("/add", response_model=schemas.CaregiverLinkOut)
def add_caregiver(
    payload: schemas.CaregiverAddIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    """MVP scope: exactly one caregiver per patient, two permission levels only."""
    existing = db.query(models.CaregiverLink).filter(
        models.CaregiverLink.patient_id == current_user.id
    ).first()
    if existing:
        existing.caregiver_email = payload.caregiver_email
        existing.permission_level = payload.permission_level
        db.commit()
        db.refresh(existing)
        return existing

    link = models.CaregiverLink(
        patient_id=current_user.id,
        caregiver_email=payload.caregiver_email,
        permission_level=payload.permission_level,
    )
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@router.get("/my-patients", response_model=list[schemas.EscalationOut])
def caregiver_view(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.caregiver)),
):
    """
    A caregiver only ever sees Emergency-reason escalations for patients who
    granted Emergency_contact — never full conversation content, and never
    Monitor-only patients' escalations here (that's a separate, quieter view
    in the full product roadmap, out of scope for the hackathon MVP).
    """
    links = db.query(models.CaregiverLink).filter(
        models.CaregiverLink.caregiver_email == current_user.email,
        models.CaregiverLink.permission_level == models.CaregiverPermission.emergency_contact,
    ).all()
    patient_ids = [link.patient_id for link in links]
    if not patient_ids:
        return []
    return db.query(models.EscalationEvent).filter(
        models.EscalationEvent.patient_id.in_(patient_ids),
        models.EscalationEvent.reason == models.InternalClass.emergency,
    ).order_by(models.EscalationEvent.created_at.desc()).all()
