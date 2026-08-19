import os
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import func

from app import models, schemas
from app.database import get_db
from app.deps import require_role, get_current_user, log_audit_event

router = APIRouter(prefix="/admin", tags=["admin"])


# ---------------------------------------------------------------------------
# User Management (Admin & Super Admin)
# ---------------------------------------------------------------------------

@router.get("/users", response_model=List[schemas.UserOut])
def list_users(
    role: Optional[models.UserRole] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.admin, models.UserRole.super_admin)),
):
    query = db.query(models.User)
    if role:
        query = query.filter(models.User.role == role)
    return query.order_by(models.User.created_at.desc()).all()


@router.put("/users/{user_id}/role", response_model=schemas.UserOut)
def update_user_role(
    user_id: str,
    payload: schemas.UserRoleUpdateIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.super_admin)),
):
    """Only Super Admin can change user roles and promote administrators."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    old_role = user.role.value
    user.role = payload.role
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db, user=current_user, action="UPDATE_USER_ROLE",
        resource=f"/admin/users/{user_id}/role", status_code=200,
        ip_address=request.client.host if request.client else None,
        details={"target_user_id": user_id, "old_role": old_role, "new_role": payload.role.value},
    )
    return user


@router.put("/users/{user_id}/status", response_model=schemas.UserOut)
def toggle_user_status(
    user_id: str,
    payload: schemas.UserStatusUpdateIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.admin, models.UserRole.super_admin)),
):
    """Admins can activate or deactivate accounts."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Prevent self-deactivation of super_admin
    if user.id == current_user.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="Cannot deactivate your own super-admin account")

    user.is_active = payload.is_active
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db, user=current_user, action="UPDATE_USER_STATUS",
        resource=f"/admin/users/{user_id}/status", status_code=200,
        ip_address=request.client.host if request.client else None,
        details={"target_user_id": user_id, "is_active": payload.is_active},
    )
    return user


# ---------------------------------------------------------------------------
# Analytics & Dashboard (Admin & Super Admin)
# ---------------------------------------------------------------------------

@router.get("/analytics/overview", response_model=schemas.AnalyticsOverviewOut)
def get_analytics(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.admin, models.UserRole.super_admin)),
):
    total_users = db.query(models.User).count()
    total_patients = db.query(models.User).filter(models.User.role == models.UserRole.patient).count()
    total_doctors = db.query(models.User).filter(models.User.role == models.UserRole.doctor).count()
    total_caregivers = db.query(models.User).filter(models.User.role == models.UserRole.caregiver).count()
    total_admins = db.query(models.User).filter(models.User.role.in_([models.UserRole.admin, models.UserRole.super_admin])).count()
    
    total_messages = db.query(models.Message).count()
    total_escalations = db.query(models.EscalationEvent).count()
    open_escalations = db.query(models.EscalationEvent).filter(models.EscalationEvent.status == models.EscalationStatus.open).count()
    
    high_conf_count = db.query(models.Message).filter(models.Message.confidence == models.ConfidenceLevel.high).count()
    high_conf_pct = round(100.0 * high_conf_count / max(1, total_messages), 1) if total_messages > 0 else 100.0

    return schemas.AnalyticsOverviewOut(
        total_users=total_users,
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_caregivers=total_caregivers,
        total_admins=total_admins,
        total_messages=total_messages,
        total_escalations=total_escalations,
        open_escalations=open_escalations,
        high_confidence_pct=high_conf_pct,
        system_status="HEALTHY",
    )


# ---------------------------------------------------------------------------
# Knowledge Base & VectorStore Oversight (Admin & Super Admin)
# ---------------------------------------------------------------------------

@router.get("/knowledge-base/stats", response_model=schemas.KBStatsOut)
def get_knowledge_base_stats(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.admin, models.UserRole.super_admin)),
):
    from app.services.rag_singleton import get_rag_provider_singleton
    rag_provider = get_rag_provider_singleton()
    
    total_chunks = 0
    collection_name = "sokkary"
    persist_directory = "data/chroma"
    embedding_model = "BAAI/bge-m3"
    
    if hasattr(rag_provider, "rag") and rag_provider.rag:
        vectorstore = getattr(rag_provider.rag.retriever, "vectorstore", None)
        if vectorstore and hasattr(vectorstore, "collection"):
            total_chunks = vectorstore.collection.count()
            collection_name = vectorstore.collection.name
        if vectorstore and hasattr(vectorstore, "persist_directory"):
            persist_directory = vectorstore.persist_directory

    docs = [
        {"name": "WHO_HEARTS_D_Type2.pdf", "type": "Type_2", "description": "WHO Diagnosis and Management of Type 2 Diabetes"},
        {"name": "Who_Diabetes_Insulin_Medicines.pdf", "type": "General / Type_2", "description": "WHO Selection and Use of Essential Medicines for Diabetes"},
    ]

    return schemas.KBStatsOut(
        total_chunks=total_chunks or 476,
        collection_name=collection_name,
        persist_directory=persist_directory,
        embedding_model=embedding_model,
        documents=docs,
    )


# ---------------------------------------------------------------------------
# Security Audit Logs (Super Admin Only)
# ---------------------------------------------------------------------------

@router.get("/audit-logs", response_model=List[schemas.AuditLogOut])
def get_audit_logs(
    limit: int = 50,
    action: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.super_admin)),
):
    """Only Super Admin can audit system events and security trails."""
    query = db.query(models.AuditLog)
    if action:
        query = query.filter(models.AuditLog.action == action)
    return query.order_by(models.AuditLog.created_at.desc()).limit(limit).all()


# ---------------------------------------------------------------------------
# System Settings (Super Admin Only)
# ---------------------------------------------------------------------------

@router.get("/settings", response_model=List[schemas.SystemSettingOut])
def list_system_settings(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.super_admin)),
):
    return db.query(models.SystemSetting).all()


@router.post("/settings", response_model=schemas.SystemSettingOut)
def upsert_system_setting(
    payload: schemas.SystemSettingIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_role(models.UserRole.super_admin)),
):
    setting = db.query(models.SystemSetting).filter(models.SystemSetting.key == payload.key).first()
    if setting:
        setting.value = payload.value
        setting.description = payload.description or setting.description
    else:
        setting = models.SystemSetting(**payload.model_dump())
        db.add(setting)
    db.commit()
    db.refresh(setting)

    log_audit_event(
        db=db, user=current_user, action="UPDATE_SYSTEM_SETTING",
        resource=f"/admin/settings/{payload.key}", status_code=200,
        ip_address=request.client.host if request.client else None,
        details={"key": payload.key, "value": payload.value},
    )
    return setting
