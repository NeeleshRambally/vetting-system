from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(255), nullable=False)
    id_number = Column(String(13), unique=True, nullable=False)
    employee_number = Column(String(50), nullable=True)
    department = Column(String(100), nullable=True)
    position = Column(String(100), nullable=True)
    risk_level = Column(String(10), default="GREEN")  # GREEN, AMBER, RED
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    companies = relationship("EmployeeCompany", back_populates="employee", cascade="all, delete-orphan")
    properties = relationship("EmployeeProperty", back_populates="employee", cascade="all, delete-orphan")
    vetting_requests = relationship("VettingRequest", back_populates="employee")


class EmployeeCompany(Base):
    __tablename__ = "employee_companies"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    company_name = Column(String(255), nullable=False)
    registration_number = Column(String(50), nullable=False)
    company_status = Column(String(50), nullable=True)
    director_status = Column(String(50), nullable=True)  # Active, Resigned, Suspended
    directorship_type = Column(String(50), nullable=True)
    role = Column(String(50), nullable=True)  # Director, Member, Trustee Member
    level = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    employee = relationship("Employee", back_populates="companies")


class EmployeeProperty(Base):
    __tablename__ = "employee_properties"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    property_description = Column(Text, nullable=False)
    property_address = Column(Text, nullable=True)
    transfer_date = Column(DateTime, nullable=True)
    title_deed_number = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    employee = relationship("Employee", back_populates="properties")
