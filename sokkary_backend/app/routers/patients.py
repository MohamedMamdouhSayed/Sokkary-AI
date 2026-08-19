from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import require_role

router = APIRouter(prefix="/patients", tags=["patients"])


@router.post("/profile", response_model=schemas.PatientProfileOut)
def upsert_profile(
    payload: schemas.PatientProfileIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    profile = db.query(models.PatientProfile).filter(
        models.PatientProfile.user_id == current_user.id
    ).first()

    if profile:
        for field, value in payload.model_dump().items():
            setattr(profile, field, value)
    else:
        profile = models.PatientProfile(user_id=current_user.id, **payload.model_dump())
        db.add(profile)

    db.commit()
    db.refresh(profile)
    return profile


@router.get("/profile", response_model=schemas.PatientProfileOut)
def get_profile(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    profile = db.query(models.PatientProfile).filter(
        models.PatientProfile.user_id == current_user.id
    ).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not created yet")
    return profile


@router.post("/connect-doctor", status_code=201)
def connect_doctor(
    payload: schemas.ConnectDoctorIn,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    """
    Simplified MVP flow: linking is immediate if the email belongs to a
    registered doctor account — no approval/invite handshake yet. That's a
    deliberate scope cut for the hackathon, not an oversight; a real
    deployment would need the doctor to accept the link first.
    """
    doctor = db.query(models.User).filter(
        models.User.email == payload.doctor_email, models.User.role == models.UserRole.doctor,
    ).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="No doctor account found with that email")

    existing = db.query(models.DoctorLink).filter(
        models.DoctorLink.doctor_id == doctor.id, models.DoctorLink.patient_id == current_user.id,
    ).first()
    if existing:
        return {"status": "already_linked", "doctor_name": doctor.full_name}

    db.add(models.DoctorLink(doctor_id=doctor.id, patient_id=current_user.id))
    db.commit()
    return {"status": "linked", "doctor_name": doctor.full_name}


@router.get("/my-doctor")
def get_my_doctor(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.patient)),
):
    link = db.query(models.DoctorLink).filter(models.DoctorLink.patient_id == current_user.id).first()
    if not link:
        return None
    doctor = db.query(models.User).filter(models.User.id == link.doctor_id).first()
    return {"id": doctor.id, "full_name": doctor.full_name, "email": doctor.email}
