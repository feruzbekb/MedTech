import hashlib
from datetime import datetime
from fastapi import FastAPI, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session

from . import models
from .database import engine, get_db, SessionLocal

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="MedClinic — Mini App")
app.add_middleware(SessionMiddleware, secret_key="klinika-super-maxfiy-kalit-2026")
app.mount("/static", StaticFiles(directory="app/static"), name="static")

templates = Jinja2Templates(directory="app/templates")


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password


def get_current_user(request: Request, db: Session = Depends(get_db)):
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_sidebar_badges(db: Session, user_id: int):
    pending_meds = (
        db.query(models.Medication)
        .filter(models.Medication.user_id == user_id, models.Medication.taken_today == False)
        .count()
    )
    unpaid_count = (
        db.query(models.Payment)
        .filter(models.Payment.user_id == user_id, models.Payment.status == "To'lanmagan")
        .count()
    )
    return {"pending_meds": pending_meds, "unpaid_count": unpaid_count}


def seed_clinic_catalog():
    db = SessionLocal()
    try:
        if db.query(models.Doctor).count() == 0:
            db.add_all([
                models.Doctor(full_name="Dr. Aliyev Sardor", specialty="Terapevt", experience="12 yil", rating="4.9", price=150000, room="104-xona"),
                models.Doctor(full_name="Dr. Karimova Malika", specialty="Kardiolog", experience="15 yil", rating="5.0", price=200000, room="208-xona"),
                models.Doctor(full_name="Dr. Rustamov Javohir", specialty="Nevropatolog", experience="9 yil", rating="4.8", price=180000, room="212-xona"),
                models.Doctor(full_name="Dr. Yusupova Dilnoza", specialty="LOR", experience="11 yil", rating="4.9", price=160000, room="109-xona"),
            ])

        if db.query(models.ServiceItem).count() == 0:
            db.add_all([
                models.ServiceItem(name="Umumiy qon tahlili (24 ko'rsatkich)", category="Laboratoriya", price=65000, duration="2 soat"),
                models.ServiceItem(name="Vitamin D (25-OH) tahlili", category="Laboratoriya", price=140000, duration="1 kun"),
                models.ServiceItem(name="Ichki a'zolar UZI tekshiruvi", category="Diagnostika", price=180000, duration="20 daqiqa"),
                models.ServiceItem(name="Yurak EKG va Exokardiografiya", category="Kardiologiya", price=220000, duration="30 daqiqa"),
                models.ServiceItem(name="Bosh miya MRT tekshiruvi", category="Diagnostika", price=550000, duration="40 daqiqa"),
            ])
        db.commit()
    finally:
        db.close()


seed_clinic_catalog()


def create_demo_data_for_user(db: Session, user: models.User):
    db.add_all([
        models.Medication(
            user_id=user.id,
            name="Vitamin D3",
            dosage="2000 ME (2 tomchidan)",
            frequency="Kuniga 1 mahal (ertalab nonushtada)",
            duration="30 kun",
            taken_today=False,
        ),
        models.MedicalHistory(
            user_id=user.id,
            visit_date="2026-11-10",
            doctor_name="Dr. Aliyev Sardor (Terapevt)",
            diagnosis="Birlamchi profilaktik ko'rik",
            notes="Umumiy holat qoniqarli. Vitamin D ichish tavsiya etildi.",
        ),
        models.LabResult(
            user_id=user.id,
            test_name="Umumiy qon tahlili (Gemoglobin)",
            test_date="2026-11-11",
            result_value="142 g/l",
            normal_range="130 - 160 g/l",
            is_normal=True,
        ),
        models.ChatMessage(
            user_id=user.id,
            sender="doctor",
            text="Assalomu alaykum! MedClinic onlayn maslahat bo'limiga xush kelibsiz. Savollaringiz bo'lsa yozib qoldiring.",
            time="09:00",
        ),
    ])
    db.commit()


# --- AUTH ---

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={})


@app.post("/login")
def login_user(request: Request, phone: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.phone == phone.strip()).first()
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request=request, name="login.html", context={"error": "Telefon raqam yoki parol noto'g'ri!"}
        )
    request.session["user_id"] = user.id
    if user.role == "doctor":
        return RedirectResponse(url="/doctor/dashboard", status_code=303)
    return RedirectResponse(url="/", status_code=303)


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html", context={})


@app.post("/register")
def register_user(
    request: Request,
    role: str = Form("patient"),
    full_name: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    specialty: str = Form("Terapevt"),
    experience: str = Form("5 yil"),
    room: str = Form("105-xona"),
    price: int = Form(150000),
    db: Session = Depends(get_db),
):
    if db.query(models.User).filter(models.User.phone == phone.strip()).first():
        return templates.TemplateResponse(
            request=request, name="register.html", context={"error": "Bu telefon raqam allaqachon ro'yxatdan o'tgan!"}
        )

    new_user = models.User(
        full_name=full_name.strip(),
        phone=phone.strip(),
        hashed_password=hash_password(password),
        role=role,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    request.session["user_id"] = new_user.id

    if role == "doctor":
        new_doc = models.Doctor(
            user_id=new_user.id,
            full_name=new_user.full_name,
            specialty=specialty,
            experience=experience,
            rating="5.0",
            price=price,
            room=room,
        )
        db.add(new_doc)
        db.commit()
        return RedirectResponse(url="/doctor/dashboard", status_code=303)

    create_demo_data_for_user(db, new_user)
    return RedirectResponse(url="/", status_code=303)


@app.get("/logout")
def logout_user(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


# --- BEMOR SAHIFALARI ---

@app.get("/", response_class=HTMLResponse)
def read_home(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if user.role == "doctor":
        return RedirectResponse(url="/doctor/dashboard", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    appointments_count = db.query(models.Appointment).filter(models.Appointment.user_id == user.id).count()
    meds = db.query(models.Medication).filter(models.Medication.user_id == user.id).all()
    history_count = db.query(models.MedicalHistory).filter(models.MedicalHistory.user_id == user.id).count()
    labs_count = db.query(models.LabResult).filter(models.LabResult.user_id == user.id).count()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "badges": badges,
            "active_page": "home",
            "appointments_count": appointments_count,
            "meds_count": len(meds),
            "history_count": history_count,
            "labs_count": labs_count,
            "meds": meds,
        },
    )


@app.get("/appointments", response_class=HTMLResponse)
def read_appointments(request: Request, doctor_id: int = None, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    doctors = db.query(models.Doctor).all()
    family = db.query(models.FamilyMember).filter(models.FamilyMember.user_id == user.id).all()
    appointments = (
        db.query(models.Appointment)
        .filter(models.Appointment.user_id == user.id)
        .order_by(models.Appointment.id.desc())
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="appointments.html",
        context={
            "user": user,
            "badges": badges,
            "active_page": "appointments",
            "appointments": appointments,
            "doctors": doctors,
            "family": family,
            "selected_doctor_id": doctor_id,
        },
    )


@app.post("/appointments/add")
def add_appointment(
    request: Request,
    doctor_id: int = Form(...),
    patient_name: str = Form(...),
    appointment_date: str = Form(...),
    appointment_time: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    doctor = db.query(models.Doctor).filter(models.Doctor.id == doctor_id).first()
    if doctor:
        new_app = models.Appointment(
            user_id=user.id,
            doctor_id=doctor.id,
            patient_name=patient_name,
            doctor_name=doctor.full_name,
            specialty=doctor.specialty,
            appointment_date=appointment_date,
            appointment_time=appointment_time,
            price=doctor.price,
        )
        db.add(new_app)

        db.add(models.Payment(
            user_id=user.id,
            service_name=f"{doctor.specialty} qabuli ({doctor.full_name})",
            amount=doctor.price,
            date=appointment_date,
            status="To'lanmagan",
        ))
        db.commit()
    return RedirectResponse(url="/appointments", status_code=303)


@app.post("/appointments/delete/{appointment_id}")
def delete_appointment(appointment_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    app_item = db.query(models.Appointment).filter(models.Appointment.id == appointment_id, models.Appointment.user_id == user.id).first()
    if app_item:
        db.delete(app_item)
        db.commit()
    return RedirectResponse(url="/appointments", status_code=303)


@app.get("/medications", response_class=HTMLResponse)
def read_medications(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    meds = db.query(models.Medication).filter(models.Medication.user_id == user.id).all()
    return templates.TemplateResponse(
        request=request, name="medications.html", context={"user": user, "badges": badges, "active_page": "medications", "meds": meds}
    )


@app.post("/medications/toggle/{med_id}")
def toggle_medication(med_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    med = db.query(models.Medication).filter(models.Medication.id == med_id, models.Medication.user_id == user.id).first()
    if med:
        med.taken_today = not med.taken_today
        db.commit()
    return RedirectResponse(url="/medications", status_code=303)


@app.get("/history", response_class=HTMLResponse)
def read_history(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    history = db.query(models.MedicalHistory).filter(models.MedicalHistory.user_id == user.id).order_by(models.MedicalHistory.id.desc()).all()
    return templates.TemplateResponse(
        request=request, name="history.html", context={"user": user, "badges": badges, "active_page": "history", "history": history}
    )


@app.get("/labs", response_class=HTMLResponse)
def read_labs(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    labs = db.query(models.LabResult).filter(models.LabResult.user_id == user.id).order_by(models.LabResult.id.desc()).all()
    return templates.TemplateResponse(
        request=request, name="labs.html", context={"user": user, "badges": badges, "active_page": "labs", "labs": labs}
    )


@app.get("/doctors", response_class=HTMLResponse)
def read_doctors(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    doctors = db.query(models.Doctor).all()
    return templates.TemplateResponse(
        request=request, name="doctors.html", context={"user": user, "badges": badges, "active_page": "doctors", "doctors": doctors}
    )


@app.get("/services", response_class=HTMLResponse)
def read_services(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    services = db.query(models.ServiceItem).all()
    return templates.TemplateResponse(
        request=request, name="services.html", context={"user": user, "badges": badges, "active_page": "services", "services": services}
    )


@app.get("/payments", response_class=HTMLResponse)
def read_payments(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    payments = db.query(models.Payment).filter(models.Payment.user_id == user.id).order_by(models.Payment.id.desc()).all()
    total_unpaid = sum(p.amount for p in payments if p.status == "To'lanmagan")
    return templates.TemplateResponse(
        request=request,
        name="payments.html",
        context={"user": user, "badges": badges, "active_page": "payments", "payments": payments, "total_unpaid": total_unpaid},
    )


@app.post("/payments/pay/{payment_id}")
@app.post("/payments/pay/{payment_id}")
@app.post("/payments/pay/{payment_id}")
def pay_invoice(payment_id: int, request: Request, method: str = Form(...), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    payment = db.query(models.Payment).filter(models.Payment.id == payment_id, models.Payment.user_id == user.id).first()
    if payment:
        payment.status = "To'langan"
        payment.method = method
        db.commit()
    return RedirectResponse(url="/payments", status_code=303)

@app.get("/chat", response_class=HTMLResponse)
def read_chat(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    messages = db.query(models.ChatMessage).filter(models.ChatMessage.user_id == user.id).all()
    return templates.TemplateResponse(
        request=request, name="chat.html", context={"user": user, "badges": badges, "active_page": "chat", "messages": messages}
    )


@app.post("/chat/send")
def send_chat(request: Request, text: str = Form(...), db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    now_time = datetime.now().strftime("%H:%M")
    db.add(models.ChatMessage(user_id=user.id, sender="patient", text=text.strip(), time=now_time))
    db.commit()
    return RedirectResponse(url="/chat", status_code=303)


@app.get("/family", response_class=HTMLResponse)
def read_family(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    family = db.query(models.FamilyMember).filter(models.FamilyMember.user_id == user.id).all()
    return templates.TemplateResponse(
        request=request, name="family.html", context={"user": user, "badges": badges, "active_page": "family", "family": family}
    )


@app.post("/family/add")
def add_family_member(
    request: Request,
    full_name: str = Form(...),
    relation: str = Form(...),
    birth_date: str = Form(...),
    blood_type: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    db.add(models.FamilyMember(
        user_id=user.id, full_name=full_name, relation=relation, birth_date=birth_date, blood_type=blood_type
    ))
    db.commit()
    return RedirectResponse(url="/family", status_code=303)


@app.get("/settings", response_class=HTMLResponse)
def read_settings(request: Request, saved: bool = False, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    badges = get_sidebar_badges(db, user.id)
    return templates.TemplateResponse(
        request=request,
        name="settings.html",
        context={"user": user, "badges": badges, "active_page": "settings", "saved": saved},
    )


@app.post("/settings/update")
def update_settings(
    request: Request,
    full_name: str = Form(...),
    birth_date: str = Form(...),
    blood_type: str = Form(...),
    allergies: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    user.full_name = full_name.strip()
    user.birth_date = birth_date
    user.blood_type = blood_type
    user.allergies = allergies.strip() or "Yo'q"
    db.commit()
    return RedirectResponse(url="/settings?saved=true", status_code=303)


# --- SHIFOKOR ROUTERINI ULASH ---
from .doctor_routes import router as doctor_router
app.include_router(doctor_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)