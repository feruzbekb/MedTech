from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String)
    phone = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="patient")  # "patient" yoki "doctor"
    birth_date = Column(String, default="1998-05-15")
    blood_type = Column(String, default="A(II) Rh+")
    allergies = Column(String, default="Yo'q")

class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    full_name = Column(String)
    specialty = Column(String)
    experience = Column(String)
    rating = Column(String, default="5.0")
    price = Column(Integer)
    room = Column(String)

class ServiceItem(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    category = Column(String)
    price = Column(Integer)
    duration = Column(String)

class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    doctor_id = Column(Integer, ForeignKey("doctors.id"), nullable=True)
    patient_name = Column(String)
    doctor_name = Column(String)
    specialty = Column(String)
    appointment_date = Column(String)
    appointment_time = Column(String)
    price = Column(Integer, default=150000)
    status = Column(String, default="Kutilmoqda")

class Medication(Base):
    __tablename__ = "medications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    name = Column(String)
    dosage = Column(String)
    frequency = Column(String)
    duration = Column(String)
    taken_today = Column(Boolean, default=False)

class MedicalHistory(Base):
    __tablename__ = "medical_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    visit_date = Column(String)
    doctor_name = Column(String)
    diagnosis = Column(String)
    notes = Column(Text)

class LabResult(Base):
    __tablename__ = "lab_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    test_name = Column(String)
    test_date = Column(String)
    result_value = Column(String)
    normal_range = Column(String)
    is_normal = Column(Boolean, default=True)

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    service_name = Column(String)
    amount = Column(Integer)
    date = Column(String)
    method = Column(String, default="Payme")
    status = Column(String, default="To'lanmagan")

class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    sender = Column(String)  # "patient" yoki "doctor"
    text = Column(Text)
    time = Column(String)

class FamilyMember(Base):
    __tablename__ = "family_members"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    full_name = Column(String)
    relation = Column(String)
    birth_date = Column(String)
    blood_type = Column(String)