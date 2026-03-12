from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class MonitoringAlert(Base):
    __tablename__ = "monitoring_alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(50), nullable=False)
    # director_state_employee, spouse_state_employee, new_judgment,
    # blacklisted, company_status_change, new_property_transfer, new_directorship
    severity = Column(String(10), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    entity_type = Column(String(20), nullable=False)  # supplier, employee
    entity_id = Column(Integer, nullable=False)
    entity_name = Column(String(255), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    is_resolved = Column(Boolean, default=False)
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    resolver = relationship("User")
