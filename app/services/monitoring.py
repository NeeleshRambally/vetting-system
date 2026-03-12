"""
Monitoring Service.
Provides monitoring status and simulated background check results.
"""

from datetime import datetime
from sqlalchemy.orm import Session
from app.models.alert import MonitoringAlert


def get_alert_stats(db: Session) -> dict:
    """Get summary statistics for monitoring alerts."""
    total = db.query(MonitoringAlert).count()
    unread = db.query(MonitoringAlert).filter(MonitoringAlert.is_read == False).count()
    unresolved = db.query(MonitoringAlert).filter(MonitoringAlert.is_resolved == False).count()

    critical = db.query(MonitoringAlert).filter(
        MonitoringAlert.severity == "CRITICAL",
        MonitoringAlert.is_resolved == False
    ).count()
    high = db.query(MonitoringAlert).filter(
        MonitoringAlert.severity == "HIGH",
        MonitoringAlert.is_resolved == False
    ).count()
    medium = db.query(MonitoringAlert).filter(
        MonitoringAlert.severity == "MEDIUM",
        MonitoringAlert.is_resolved == False
    ).count()
    low = db.query(MonitoringAlert).filter(
        MonitoringAlert.severity == "LOW",
        MonitoringAlert.is_resolved == False
    ).count()

    return {
        "total": total,
        "unread": unread,
        "unresolved": unresolved,
        "critical": critical,
        "high": high,
        "medium": medium,
        "low": low,
    }


def mark_alert_read(db: Session, alert_id: int) -> bool:
    alert = db.query(MonitoringAlert).filter(MonitoringAlert.id == alert_id).first()
    if alert:
        alert.is_read = True
        db.commit()
        return True
    return False


def resolve_alert(db: Session, alert_id: int, user_id: int) -> bool:
    alert = db.query(MonitoringAlert).filter(MonitoringAlert.id == alert_id).first()
    if alert:
        alert.is_resolved = True
        alert.resolved_by = user_id
        alert.resolved_at = datetime.utcnow()
        db.commit()
        return True
    return False
