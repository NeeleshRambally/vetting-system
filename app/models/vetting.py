from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class VettingRequest(Base):
    __tablename__ = "vetting_requests"

    id = Column(Integer, primary_key=True, index=True)
    request_type = Column(String(20), nullable=False)  # supplier, employee
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=True)
    requested_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(String(20), default="pending")  # pending, in_progress, completed, failed
    risk_level = Column(String(10), nullable=True)  # GREEN, AMBER, RED
    caat_score = Column(Integer, nullable=True)  # AGSA CAAT alignment score (0-100)
    summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    supplier = relationship("Supplier", back_populates="vetting_requests")
    employee = relationship("Employee", back_populates="vetting_requests")
    requestor = relationship("User")
    results = relationship("VettingResult", back_populates="vetting_request", cascade="all, delete-orphan")


class VettingResult(Base):
    __tablename__ = "vetting_results"

    id = Column(Integer, primary_key=True, index=True)
    vetting_request_id = Column(Integer, ForeignKey("vetting_requests.id"), nullable=False)
    check_type = Column(String(50), nullable=False)
    # company_registration, directorships, state_employee, spouse_check,
    # judgments, blacklist, property_transfer
    check_status = Column(String(20), nullable=False)  # pass, fail, warning
    details = Column(Text, nullable=True)
    raw_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    vetting_request = relationship("VettingRequest", back_populates="results")
