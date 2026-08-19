from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, log_audit_event
from app.security import hash_password, verify_password, create_access_token, validate_password_strength

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: schemas.UserCreate, request: Request, db: Session = Depends(get_db)):
    if not validate_password_strength(payload.password):
        raise HTTPException(
            status_code=400,
            detail="Password must be at least 6 characters long",
        )

    existing = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing:
        log_audit_event(
            db=db, user=None, action="REGISTER_FAILED_DUPLICATE",
            resource=f"/auth/register?email={payload.email}", status_code=400,
            ip_address=request.client.host if request.client else None,
        )
        raise HTTPException(status_code=400, detail="Email already registered")

    # Public signup may be patient, doctor, or caregiver. Admin roles cannot be self-assigned.
    requested = payload.role or models.UserRole.patient
    if requested in (models.UserRole.admin, models.UserRole.super_admin):
        assigned_role = models.UserRole.patient
    else:
        assigned_role = requested

    user = models.User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
        role=assigned_role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_audit_event(
        db=db, user=user, action="REGISTER_SUCCESS",
        resource=f"/auth/register", status_code=201,
        ip_address=request.client.host if request.client else None,
        details={"assigned_role": assigned_role.value},
    )
    return user


@router.post("/login", response_model=schemas.Token)
def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        log_audit_event(
            db=db, user=None, action="LOGIN_FAILED_BAD_CREDENTIALS",
            resource=f"/auth/login", status_code=401,
            ip_address=request.client.host if request.client else None,
            details={"attempted_email": form_data.username},
        )
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    if not getattr(user, "is_active", True):
        log_audit_event(
            db=db, user=user, action="LOGIN_FAILED_DEACTIVATED",
            resource=f"/auth/login", status_code=403,
            ip_address=request.client.host if request.client else None,
        )
        raise HTTPException(status_code=403, detail="Account is deactivated")

    token = create_access_token(subject=user.id, extra_claims={"role": user.role.value})
    
    log_audit_event(
        db=db, user=user, action="LOGIN_SUCCESS",
        resource=f"/auth/login", status_code=200,
        ip_address=request.client.host if request.client else None,
        details={"role": user.role.value},
    )
    return schemas.Token(
        access_token=token,
        token_type="bearer",
        user=schemas.UserOut.model_validate(user),
    )


@router.get("/me", response_model=schemas.UserOut)
def me(current_user: models.User = Depends(get_current_user)):
    return current_user
