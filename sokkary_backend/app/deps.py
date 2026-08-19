from typing import Optional, List
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import decode_access_token
from app import models

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> models.User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    user_id = decode_access_token(token)
    if user_id is None:
        raise credentials_error
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if user is None:
        raise credentials_error
    if not getattr(user, "is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated. Please contact an administrator.",
        )
    return user


def require_role(*roles: models.UserRole):
    """
    Strict RBAC: a user must hold one of the listed roles.
    Super Admin is break-glass and may access any protected endpoint.
    Admin does not inherit patient/doctor/caregiver APIs.
    """
    def checker(user: models.User = Depends(get_current_user)) -> models.User:
        if user.role == models.UserRole.super_admin:
            return user
        if user.role in roles:
            return user
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: requires one of [{', '.join(r.value for r in roles)}]",
        )
    return checker


def log_audit_event(
    db: Session,
    user: Optional[models.User],
    action: str,
    resource: str,
    status_code: int = 200,
    ip_address: Optional[str] = None,
    details: Optional[dict] = None,
) -> models.AuditLog:
    """Helper to persist audit entries for security and compliance."""
    log = models.AuditLog(
        user_id=user.id if user else None,
        user_email=user.email if user else None,
        user_role=user.role.value if user and hasattr(user.role, "value") else (str(user.role) if user else "guest"),
        action=action,
        resource=resource,
        status_code=status_code,
        ip_address=ip_address,
        details=details or {},
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def validate_patient_ownership_or_doctor(
    patient_id: str,
    current_user: models.User,
    db: Session,
) -> bool:
    """
    Validates that the current user is authorized to access patient_id's data:
    1. The user IS the patient
    2. The user is a doctor assigned to this patient via DoctorLink
    3. The user is an admin or super_admin
    """
    if current_user.role in (models.UserRole.super_admin, models.UserRole.admin):
        return True
    if current_user.id == patient_id:
        return True
    if current_user.role == models.UserRole.doctor:
        link = db.query(models.DoctorLink).filter(
            models.DoctorLink.doctor_id == current_user.id,
            models.DoctorLink.patient_id == patient_id,
        ).first()
        if link:
            return True
    return False


def validate_message_access(
    message_id: str,
    current_user: models.User,
    db: Session,
) -> models.Message:
    """
    Prevents IDOR/BOLA: ensures message exists and requesting user is the patient
    who sent it, their linked doctor, or an admin.
    """
    message = db.query(models.Message).filter(models.Message.id == message_id).first()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    
    conversation = db.query(models.Conversation).filter(
        models.Conversation.id == message.conversation_id
    ).first()
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if not validate_patient_ownership_or_doctor(conversation.patient_id, current_user, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: you do not have permission to view this message trace",
        )
    return message
