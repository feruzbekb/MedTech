from datetime import datetime
from fastapi import APIRouter, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from . import models
from .database import get_db

router = APIRouter(prefix="/doctor", tags=["Doctor"])
templates = Jinja2Templates(directory="app/templates")


def get_current_doctor(request: Request, db: Session):
    user_id = request.session.get("user_id")
    if not user_id:
        return None, None
    user = db.query(models.User).filter(models.User.id == user_id, models.User.role == "doctor").first()
    if not user:
        return None, None
    doctor = db.query(models.Doctor).filter(models.Doctor.user_id == user.id).first()
    return user, doctor


def get_doctor_badges(db: Session, doctor_id: int):
    waiting = (
        db.query(models.Appointment)
        .filter(models.Appointment.doctor_id == doctor_id, models.Appointment.status == "Kutilmoqda")
        .count()
    )
    return {"waiting_count": waiting}


# 1. ISH STOLI (DASHBOARD)
@router.get("/dashboard", response_class=HTMLResponse)
def doctor_dashboard(request: Request, db: Session = Depends(get_db)):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_doctor_badges(db, doctor.id)
    appointments = (
        db.query(models.Appointment)
        .filter(models.Appointment.doctor_id == doctor.id)
        .order_by(models.Appointment.id.desc())
        .all()
    )
    patients_count = db.query(models.User).filter(models.User.role == "patient").count()
    done_count = sum(1 for a in appointments if a.status == "Yakunlandi")
    total_income = sum(a.price for a in appointments if a.status == "Yakunlandi")

    return templates.TemplateResponse(
        request=request,
        name="doctor/dashboard.html",
        context={
            "user": user,
            "doctor": doctor,
            "badges": badges,
            "active_page": "dashboard",
            "appointments": appointments,
            "patients_count": patients_count,
            "done_count": done_count,
            "total_income": total_income,
        },
    )


@router.post("/appointments/status/{app_id}")
def update_appointment_status(
    app_id: int,
    status: str = Form(...),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    app_item = (
        db.query(models.Appointment)
        .filter(models.Appointment.id == app_id, models.Appointment.doctor_id == doctor.id)
        .first()
    )
    if app_item:
        app_item.status = status
        db.commit()
    return RedirectResponse(url="/doctor/dashboard", status_code=303)


# 2. BEMORLAR BAZASI VA TIBBIY KARTALAR
@router.get("/patients", response_class=HTMLResponse)
def doctor_patients_list(request: Request, db: Session = Depends(get_db)):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_doctor_badges(db, doctor.id)
    patients = db.query(models.User).filter(models.User.role == "patient").order_by(models.User.id.desc()).all()

    return templates.TemplateResponse(
        request=request,
        name="doctor/patients.html",
        context={
            "user": user,
            "doctor": doctor,
            "badges": badges,
            "active_page": "patients",
            "patients": patients,
        },
    )


@router.get("/patient/{patient_id}", response_class=HTMLResponse)
def doctor_patient_detail(
    patient_id: int,
    request: Request,
    saved: str = None,
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_doctor_badges(db, doctor.id)
    patient = db.query(models.User).filter(models.User.id == patient_id, models.User.role == "patient").first()
    if not patient:
        return RedirectResponse(url="/doctor/patients", status_code=303)

    meds = db.query(models.Medication).filter(models.Medication.user_id == patient.id).order_by(models.Medication.id.desc()).all()
    history = db.query(models.MedicalHistory).filter(models.MedicalHistory.user_id == patient.id).order_by(models.MedicalHistory.id.desc()).all()
    labs = db.query(models.LabResult).filter(models.LabResult.user_id == patient.id).order_by(models.LabResult.id.desc()).all()

    return templates.TemplateResponse(
        request=request,
        name="doctor/patient_detail.html",
        context={
            "user": user,
            "doctor": doctor,
            "badges": badges,
            "active_page": "patients",
            "patient": patient,
            "meds": meds,
            "history": history,
            "labs": labs,
            "saved": saved,
        },
    )


# 3. TEZKOR RETSEPT VA TASHXIS YOZISH SAHIFASI
@router.get("/prescribe", response_class=HTMLResponse)
def doctor_prescribe_page(request: Request, saved: bool = False, db: Session = Depends(get_db)):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_doctor_badges(db, doctor.id)
    patients = db.query(models.User).filter(models.User.role == "patient").all()

    return templates.TemplateResponse(
        request=request,
        name="doctor/prescribe.html",
        context={
            "user": user,
            "doctor": doctor,
            "badges": badges,
            "active_page": "prescribe",
            "patients": patients,
            "saved": saved,
        },
    )


@router.post("/prescribe/submit")
def doctor_prescribe_submit(
    patient_id: int = Form(...),
    diagnosis: str = Form(...),
    notes: str = Form(...),
    med_name: str = Form(""),
    dosage: str = Form(""),
    frequency: str = Form(""),
    duration: str = Form(""),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    today_str = datetime.now().strftime("%Y-%m-%d")
    db.add(models.MedicalHistory(
        user_id=patient_id,
        visit_date=today_str,
        doctor_name=f"{doctor.full_name} ({doctor.specialty})",
        diagnosis=diagnosis.strip(),
        notes=notes.strip(),
    ))

    if med_name.strip():
        db.add(models.Medication(
            user_id=patient_id,
            name=med_name.strip(),
            dosage=dosage.strip() or "1 tabletkadan",
            frequency=frequency.strip() or "Kuniga 2 mahal",
            duration=duration.strip() or "7 kun",
            taken_today=False,
        ))

    db.commit()
    return RedirectResponse(url="/doctor/prescribe?saved=true", status_code=303)


@router.post("/patient/{patient_id}/add-medication")
def doctor_add_medication(
    patient_id: int,
    name: str = Form(...),
    dosage: str = Form(...),
    frequency: str = Form(...),
    duration: str = Form(...),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    db.add(models.Medication(
        user_id=patient_id,
        name=name.strip(),
        dosage=dosage.strip(),
        frequency=frequency.strip(),
        duration=duration.strip(),
        taken_today=False,
    ))
    db.commit()
    return RedirectResponse(url=f"/doctor/patient/{patient_id}?saved=med", status_code=303)


@router.post("/patient/{patient_id}/add-history")
def doctor_add_history(
    patient_id: int,
    diagnosis: str = Form(...),
    notes: str = Form(...),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    today_str = datetime.now().strftime("%Y-%m-%d")
    db.add(models.MedicalHistory(
        user_id=patient_id,
        visit_date=today_str,
        doctor_name=f"{doctor.full_name} ({doctor.specialty})",
        diagnosis=diagnosis.strip(),
        notes=notes.strip(),
    ))
    db.commit()
    return RedirectResponse(url=f"/doctor/patient/{patient_id}?saved=history", status_code=303)


@router.post("/patient/{patient_id}/add-lab")
def doctor_add_lab(
    patient_id: int,
    test_name: str = Form(...),
    result_value: str = Form(...),
    normal_range: str = Form(...),
    is_normal: str = Form("true"),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    today_str = datetime.now().strftime("%Y-%m-%d")
    db.add(models.LabResult(
        user_id=patient_id,
        test_name=test_name.strip(),
        test_date=today_str,
        result_value=result_value.strip(),
        normal_range=normal_range.strip(),
        is_normal=(is_normal == "true"),
    ))
    db.commit()
    return RedirectResponse(url=f"/doctor/patient/{patient_id}?saved=lab", status_code=303)


# 4. BEMORLAR BILAN ONLAYN CHAT
@router.get("/chat", response_class=HTMLResponse)
def doctor_chat_page(
    request: Request,
    patient_id: int = None,
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_doctor_badges(db, doctor.id)
    patients = db.query(models.User).filter(models.User.role == "patient").all()
    selected_patient = None
    messages = []

    if patients:
        if patient_id:
            selected_patient = db.query(models.User).filter(models.User.id == patient_id, models.User.role == "patient").first()
        if not selected_patient:
            selected_patient = patients[0]

        messages = db.query(models.ChatMessage).filter(models.ChatMessage.user_id == selected_patient.id).all()

    return templates.TemplateResponse(
        request=request,
        name="doctor/chat.html",
        context={
            "user": user,
            "doctor": doctor,
            "badges": badges,
            "active_page": "chat",
            "patients": patients,
            "selected_patient": selected_patient,
            "messages": messages,
        },
    )


@router.post("/chat/send/{patient_id}")
def doctor_send_chat(
    patient_id: int,
    text: str = Form(...),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    now_time = datetime.now().strftime("%H:%M")
    db.add(models.ChatMessage(
        user_id=patient_id,
        sender="doctor",
        text=f"[{doctor.full_name}]: {text.strip()}",
        time=now_time,
    ))
    db.commit()
    return RedirectResponse(url=f"/doctor/chat?patient_id={patient_id}", status_code=303)


# 5. SHIFOKOR PROFILI VA SOZLAMALAR
@router.get("/profile", response_class=HTMLResponse)
def doctor_profile_page(request: Request, saved: bool = False, db: Session = Depends(get_db)):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_doctor_badges(db, doctor.id)
    return templates.TemplateResponse(
        request=request,
        name="doctor/profile.html",
        context={
            "user": user,
            "doctor": doctor,
            "badges": badges,
            "active_page": "profile",
            "saved": saved,
        },
    )


@router.post("/profile/update")
def doctor_profile_update(
    full_name: str = Form(...),
    specialty: str = Form(...),
    experience: str = Form(...),
    room: str = Form(...),
    price: int = Form(...),
    request: Request = Depends(),
    db: Session = Depends(get_db),
):
    user, doctor = get_current_doctor(request, db)
    if not user or not doctor:
        return RedirectResponse(url="/login", status_code=303)

    user.full_name = full_name.strip()
    doctor.full_name = full_name.strip()
    doctor.specialty = specialty.strip()
    doctor.experience = experience.strip()
    doctor.room = room.strip()
    doctor.price = price
    db.commit()
    return RedirectResponse(url="/doctor/profile?saved=true", status_code=303)