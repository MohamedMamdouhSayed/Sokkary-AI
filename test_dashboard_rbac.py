"""
Focused RBAC + dashboard API tests.

Uses an in-memory SQLite database and does NOT import app.main, so RAG/Chroma
is never loaded. Safe to run without wiping the local sokkary.db.
"""
import os
import sys

BACKEND_DIR = os.path.join(os.path.dirname(__file__), "sokkary_backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app import models, security
from app.routers import auth, dashboard, doctor, admin, caregiver, patients, tracking, judge

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)

app = FastAPI()
app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(doctor.router)
app.include_router(admin.router)
app.include_router(caregiver.router)
app.include_router(patients.router)
app.include_router(tracking.router)
app.include_router(judge.router)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

db = TestingSessionLocal()

patient = models.User(
    email="patient.rbac@test.com",
    hashed_password=security.hash_password("Patient123!"),
    full_name="Test Patient",
    role=models.UserRole.patient,
)
doctor_user = models.User(
    email="doctor.rbac@test.com",
    hashed_password=security.hash_password("Doctor123!"),
    full_name="Test Doctor",
    role=models.UserRole.doctor,
)
caregiver_user = models.User(
    email="caregiver.rbac@test.com",
    hashed_password=security.hash_password("Caregiver123!"),
    full_name="Test Caregiver",
    role=models.UserRole.caregiver,
)
admin_user = models.User(
    email="admin.rbac@test.com",
    hashed_password=security.hash_password("Admin123!"),
    full_name="Test Admin",
    role=models.UserRole.admin,
)
super_admin = models.User(
    email="super.rbac@test.com",
    hashed_password=security.hash_password("SuperAdmin123!"),
    full_name="Test Super Admin",
    role=models.UserRole.super_admin,
)
db.add_all([patient, doctor_user, caregiver_user, admin_user, super_admin])
db.commit()
db.refresh(patient)
db.refresh(doctor_user)
db.refresh(caregiver_user)

db.add(models.PatientProfile(
    user_id=patient.id,
    diabetes_type=models.DiabetesType.type_2,
    age_group=models.AgeGroup.adult,
    treatment_type=models.TreatmentType.oral_medication,
    preferred_language=models.Language.english,
))
db.add(models.DoctorLink(doctor_id=doctor_user.id, patient_id=patient.id))
db.add(models.CaregiverLink(
    patient_id=patient.id,
    caregiver_email=caregiver_user.email,
    caregiver_user_id=caregiver_user.id,
    permission_level=models.CaregiverPermission.emergency_contact,
))
db.add(models.Reminder(
    patient_id=patient.id,
    title="Metformin",
    reminder_type=models.ReminderType.medication,
    time_of_day="08:00",
))
db.commit()


def token_for(user):
    return security.create_access_token(user.id, {"role": user.role.value})


def headers(user):
    return {"Authorization": f"Bearer {token_for(user)}"}


print("=== Dashboard + RBAC verification ===")

# Auth
login = client.post("/auth/login", data={"username": patient.email, "password": "Patient123!"})
assert login.status_code == 200, login.text
assert login.json()["user"]["role"] == "patient"
print("[PASS] Login + JWT")

reg = client.post("/auth/register", json={
    "email": "hacker.rbac@test.com",
    "password": "Password123!",
    "full_name": "Hacker",
    "role": "super_admin",
})
assert reg.status_code == 201
assert reg.json()["role"] == "patient"
print("[PASS] Public register cannot escalate role")

# Dashboard RBAC
assert client.get("/dashboard/patient").status_code == 401
assert client.get("/dashboard/patient", headers=headers(doctor_user)).status_code == 403
assert client.get("/dashboard/patient", headers=headers(admin_user)).status_code == 403
p_dash = client.get("/dashboard/patient", headers=headers(patient))
assert p_dash.status_code == 200, p_dash.text
assert p_dash.json()["medication_reminders"][0]["title"] == "Metformin"
print("[PASS] Patient dashboard isolated")

assert client.get("/dashboard/doctor", headers=headers(patient)).status_code == 403
d_dash = client.get("/dashboard/doctor", headers=headers(doctor_user))
assert d_dash.status_code == 200, d_dash.text
assert d_dash.json()["stats"]["total_patients"] == 1
print("[PASS] Doctor dashboard isolated")

assert client.get("/dashboard/caregiver", headers=headers(patient)).status_code == 403
c_dash = client.get("/dashboard/caregiver", headers=headers(caregiver_user))
assert c_dash.status_code == 200, c_dash.text
assert len(c_dash.json()["assigned_patients"]) == 1
print("[PASS] Caregiver dashboard isolated")

assert client.get("/admin/analytics/overview", headers=headers(patient)).status_code == 403
assert client.get("/admin/analytics/overview", headers=headers(admin_user)).status_code == 200
assert client.get("/admin/users", headers=headers(admin_user)).status_code == 200
assert client.put(
    f"/admin/users/{patient.id}/role",
    json={"role": "doctor"},
    headers=headers(admin_user),
).status_code == 403
print("[PASS] Admin APIs; role changes reserved for super_admin")

# Super admin break-glass on dashboards
assert client.get("/dashboard/patient", headers=headers(super_admin)).status_code == 200
print("[PASS] Super admin break-glass")

db.close()
print("=== ALL FOCUSED CHECKS PASSED ===")
