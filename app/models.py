from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String)
    phone = Column(String, unique=True, index=True)
    hashed_password = Column(String)

class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    doctor_name = Column(String, index=True)
    specialty = Column(String)
    appointment_date = Column(String)
    appointment_time = Column(String)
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