from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import require_role
from app.routers.tracking import _build_report

router = APIRouter(prefix="/doctor", tags=["doctor"])


@router.get("/patients", response_model=list[schemas.LinkedPatientOut])
def linked_patients(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.doctor)),
):
    links = db.query(models.DoctorLink).filter(models.DoctorLink.doctor_id == current_user.id).all()
    out = []
    for link in links:
        patient = db.query(models.User).filter(models.User.id == link.patient_id).first()
        profile = db.query(models.PatientProfile).filter(
            models.PatientProfile.user_id == link.patient_id
        ).first()
        open_count = db.query(models.EscalationEvent).filter(
            models.EscalationEvent.patient_id == link.patient_id,
            models.EscalationEvent.status == models.EscalationStatus.open,
        ).count()
        out.append(schemas.LinkedPatientOut(
            patient_id=link.patient_id,
            full_name=patient.full_name if patient else "Unknown",
            diabetes_type=profile.diabetes_type if profile else None,
            open_escalations=open_count,
        ))
    return out


@router.get("/escalations", response_model=list[schemas.EscalationOut])
def escalations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.doctor)),
):
    """
    Read-only feed. This is the whole Doctor Dashboard MVP per the proposal:
    no treatment action, no dosage edit — the doctor observes, never
    intervenes through the system.
    """
    patient_ids = [
        link.patient_id for link in
        db.query(models.DoctorLink).filter(models.DoctorLink.doctor_id == current_user.id).all()
    ]
    if not patient_ids:
        return []
    return db.query(models.EscalationEvent).filter(
        models.EscalationEvent.patient_id.in_(patient_ids)
    ).order_by(models.EscalationEvent.created_at.desc()).all()


@router.post("/escalations/{escalation_id}/mark-reviewed", response_model=schemas.EscalationOut)
def mark_reviewed(
    escalation_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.doctor)),
):
    escalation = db.query(models.EscalationEvent).filter(
        models.EscalationEvent.id == escalation_id
    ).first()
    if not escalation:
        raise HTTPException(status_code=404, detail="Escalation not found")
    
    # BOLA Protection: Verify doctor is linked to this patient (or is admin/super_admin)
    if current_user.role not in (models.UserRole.admin, models.UserRole.super_admin):
        link = db.query(models.DoctorLink).filter(
            models.DoctorLink.doctor_id == current_user.id,
            models.DoctorLink.patient_id == escalation.patient_id,
        ).first()
        if not link:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to review escalations for an unlinked patient",
            )

    escalation.status = models.EscalationStatus.reviewed
    db.commit()
    db.refresh(escalation)
    return escalation


@router.get("/patients/{patient_id}/summary", response_model=schemas.ReportOut)
def patient_summary(
    patient_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.doctor)),
):
    """
    "Open a patient summary" from the design goal — read-only, and only
    for patients actually linked to this doctor. Reuses the exact same
    report builder the patient sees on their own Reports page, so doctor
    and patient are always looking at the same numbers.
    """
    link = db.query(models.DoctorLink).filter(
        models.DoctorLink.doctor_id == current_user.id, models.DoctorLink.patient_id == patient_id,
    ).first()
    if not link:
        from fastapi import HTTPException
        raise HTTPException(status_code=403, detail="This patient is not linked to your account")
    return _build_report(db, patient_id)
