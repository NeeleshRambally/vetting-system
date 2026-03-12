from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    company_name = Column(String(255), nullable=False)
    registration_number = Column(String(50), unique=True, nullable=False)
    trading_name = Column(String(255), nullable=True)
    vat_number = Column(String(50), nullable=True)
    csd_number = Column(String(50), nullable=True)
    company_type = Column(String(50), nullable=True)  # PTY, CC, SOC, NPC, etc.
    company_status = Column(String(50), nullable=True)  # In Business, Liquidated, etc.
    registration_date = Column(DateTime, nullable=True)
    physical_address = Column(Text, nullable=True)
    contact_person = Column(String(255), nullable=True)
    contact_phone = Column(String(50), nullable=True)
    contact_email = Column(String(255), nullable=True)
    is_blacklisted = Column(Boolean, default=False)
    risk_level = Column(String(10), default="GREEN")  # GREEN, AMBER, RED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    directors = relationship("Director", back_populates="supplier", cascade="all, delete-orphan")
    vetting_requests = relationship("VettingRequest", back_populates="supplier")


class Director(Base):
    __tablename__ = "directors"

    id = Column(Integer, primary_key=True, index=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    full_name = Column(String(255), nullable=False)
    id_number = Column(String(13), nullable=True)
    director_status = Column(String(50), nullable=True)  # Active, Resigned, Suspended
    directorship_type = Column(String(50), nullable=True)  # Active, Alternating
    role = Column(String(50), nullable=True)  # Director, Member, Trustee Member
    level = Column(Integer, default=1)  # 1, 2, 3 (depth in company structure)
    is_state_employee = Column(Boolean, default=False)
    state_department = Column(String(255), nullable=True)
    state_employee_number = Column(String(50), nullable=True)
    spouse_is_state_employee = Column(Boolean, default=False)
    spouse_name = Column(String(255), nullable=True)
    spouse_department = Column(String(255), nullable=True)
    has_judgments = Column(Boolean, default=False)
    judgment_details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    supplier = relationship("Supplier", back_populates="directors")
