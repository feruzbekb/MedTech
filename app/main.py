import hashlib
from fastapi import FastAPI, Request, Depends, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy.orm import Session

from . import models
from .database import engine, get_db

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


def create_demo_data_for_user(db: Session, user_id: int):
    db.add_all([
        models.Medication(
            user_id=user_id,
            name="Amoksitsillin",
            dosage="500 mg (1 kapsuladan)",
            frequency="Kuniga 3 mahal (ovqatdan keyin)",
            duration="7 kun",
            taken_today=True,
        ),
        models.Medication(
            user_id=user_id,
            name="Vitamin D3",
            dosage="2000 ME (2 tomchidan)",
            frequency="Kuniga 1 mahal (ertalab nonushtada)",
            duration="30 kun",
            taken_today=False,
        ),
        models.MedicalHistory(
            user_id=user_id,
            visit_date="2026-11-10",
            doctor_name="Dr. Aliyev Sardor (Terapevt)",
            diagnosis="O'tkir respirator virusli infeksiya (O'RVI)",
            notes="Ko'p suyuqlik ichish va tayinlangan dorilarni 7 kun davomida o'z vaqtida ichish tavsiya etildi.",
        ),
        models.LabResult(
            user_id=user_id,
            test_name="Umumiy qon tahlili (Gemoglobin)",
            test_date="2026-11-11",
            result_value="142 g/l",
            normal_range="130 - 160 g/l",
            is_normal=True,
        ),
        models.LabResult(
            user_id=user_id,
            test_name="Vitamin D (25-OH)",
            test_date="2026-11-11",
            result_value="19 ng/ml",
            normal_range="30 - 100 ng/ml",
            is_normal=False,
        ),
    ])
    db.commit()


# --- AUTH (LOGIN / REGISTER / LOGOUT) ---

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={})


@app.post("/login")
def login_user(
    request: Request,
    phone: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.query(models.User).filter(models.User.phone == phone.strip()).first()
    if not user or not verify_password(password, user.hashed_password):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Telefon raqam yoki parol noto'g'ri!"},
        )
    request.session["user_id"] = user.id
    return RedirectResponse(url="/", status_code=303)


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request=request, name="register.html", context={})


@app.post("/register")
def register_user(
    request: Request,
    full_name: str = Form(...),
    phone: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    existing_user = db.query(models.User).filter(models.User.phone == phone.strip()).first()
    if existing_user:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Bu telefon raqam allaqachon ro'yxatdan o'tgan!"},
        )

    new_user = models.User(
        full_name=full_name.strip(),
        phone=phone.strip(),
        hashed_password=hash_password(password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    create_demo_data_for_user(db, new_user.id)

    request.session["user_id"] = new_user.id
    return RedirectResponse(url="/", status_code=303)


@app.get("/logout")
def logout_user(request: Request):
    request.session.clear()
    return RedirectResponse(url="/login", status_code=303)


# --- ASOSIY SAHIFALAR ---

@app.get("/", response_class=HTMLResponse)
def read_home(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    appointments_count = db.query(models.Appointment).filter(models.Appointment.user_id == user.id).count()
    meds = db.query(models.Medication).filter(models.Medication.user_id == user.id).all()
    history_count = db.query(models.MedicalHistory).filter(models.MedicalHistory.user_id == user.id).count()
    labs_count = db.query(models.LabResult).filter(models.LabResult.user_id == user.id).count()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "active_page": "home",
            "appointments_count": appointments_count,
            "meds_count": len(meds),
            "history_count": history_count,
            "labs_count": labs_count,
            "meds": meds,
        },
    )


@app.get("/appointments", response_class=HTMLResponse)
def read_appointments(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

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
            "active_page": "appointments",
            "appointments": appointments,
        },
    )


@app.post("/appointments/add")
def add_appointment(
    request: Request,
    specialty: str = Form(...),
    doctor_name: str = Form(...),
    appointment_date: str = Form(...),
    appointment_time: str = Form(...),
    db: Session = Depends(get_db),
):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    new_app = models.Appointment(
        user_id=user.id,
        specialty=specialty,
        doctor_name=doctor_name,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
    )
    db.add(new_app)
    db.commit()
    return RedirectResponse(url="/appointments", status_code=303)


@app.post("/appointments/delete/{appointment_id}")
def delete_appointment(appointment_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    app_item = (
        db.query(models.Appointment)
        .filter(models.Appointment.id == appointment_id, models.Appointment.user_id == user.id)
        .first()
    )
    if app_item:
        db.delete(app_item)
        db.commit()
    return RedirectResponse(url="/appointments", status_code=303)


@app.get("/medications", response_class=HTMLResponse)
def read_medications(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    meds = db.query(models.Medication).filter(models.Medication.user_id == user.id).all()
    return templates.TemplateResponse(
        request=request,
        name="medications.html",
        context={
            "user": user,
            "active_page": "medications",
            "meds": meds,
        },
    )


@app.post("/medications/toggle/{med_id}")
def toggle_medication(med_id: int, request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    med = (
        db.query(models.Medication)
        .filter(models.Medication.id == med_id, models.Medication.user_id == user.id)
        .first()
    )
    if med:
        med.taken_today = not med.taken_today
        db.commit()
    return RedirectResponse(url="/medications", status_code=303)


@app.get("/history", response_class=HTMLResponse)
def read_history(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    history = (
        db.query(models.MedicalHistory)
        .filter(models.MedicalHistory.user_id == user.id)
        .order_by(models.MedicalHistory.id.desc())
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="history.html",
        context={
            "user": user,
            "active_page": "history",
            "history": history,
        },
    )


@app.get("/labs", response_class=HTMLResponse)
def read_labs(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if not user:
        return RedirectResponse(url="/login", status_code=303)

    labs = (
        db.query(models.LabResult)
        .filter(models.LabResult.user_id == user.id)
        .order_by(models.LabResult.id.desc())
        .all()
    )
    return templates.TemplateResponse(
        request=request,
        name="labs.html",
        context={
            "user": user,
            "active_page": "labs",
            "labs": labs,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)