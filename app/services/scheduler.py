"""
Background Monitoring Scheduler.
Periodically re-runs verification checks on all existing suppliers and employees
to detect changes and generate new alerts (on-going monitoring).

Uses a simple background thread with APScheduler-style logic.
Runs every configurable interval (default: every 24 hours in production,
every 60 seconds in demo mode for testing).
"""

import threading
import time
import logging
from datetime import datetime

from app.database import SessionLocal
from app.models.supplier import Supplier, Director
from app.models.employee import Employee
from app.models.alert import MonitoringAlert
from app.services import (
    cipc_service,
    director_service,
    state_employee_service,
    spouse_check_service,
    judgment_service,
    blacklist_service,
    property_service,
)

logger = logging.getLogger("monitoring_scheduler")

# Monitoring interval in seconds (300 = 5 minutes for demo; production would be 86400 = 24h)
MONITORING_INTERVAL = 300
_scheduler_thread = None
_scheduler_running = False


def _create_alert_if_new(db, alert_type, severity, entity_type, entity_id,
                         entity_name, title, description):
    """Only create an alert if an identical unresolved alert doesn't already exist."""
    existing = db.query(MonitoringAlert).filter(
        MonitoringAlert.alert_type == alert_type,
        MonitoringAlert.entity_type == entity_type,
        MonitoringAlert.entity_id == entity_id,
        MonitoringAlert.title == title,
        MonitoringAlert.is_resolved == False,
    ).first()
    if not existing:
        alert = MonitoringAlert(
            alert_type=alert_type,
            severity=severity,
            entity_type=entity_type,
            entity_id=entity_id,
            entity_name=entity_name,
            title=title,
            description=description,
        )
        db.add(alert)
        return True
    return False


def monitor_suppliers(db):
    """Re-check all suppliers for changes."""
    suppliers = db.query(Supplier).all()
    alerts_created = 0

    for supplier in suppliers:
        try:
            # Re-check company status
            company_data = cipc_service.verify_company_registration(
                supplier.registration_number
            )
            new_status = company_data.get("status", "Unknown")
            if new_status != supplier.company_status and new_status != "Not Found":
                if _create_alert_if_new(
                    db, "company_status_change", "HIGH",
                    "supplier", supplier.id, supplier.company_name,
                    f"Company status changed: {supplier.company_name}",
                    f"Status changed from '{supplier.company_status}' to "
                    f"'{new_status}' for {supplier.company_name} "
                    f"({supplier.registration_number})."
                ):
                    alerts_created += 1
                supplier.company_status = new_status

            # Re-check directors for state employment
            directors = db.query(Director).filter(
                Director.supplier_id == supplier.id
            ).all()
            dir_list = [
                {"full_name": d.full_name, "id_number": d.id_number}
                for d in directors if d.id_number
            ]

            if dir_list:
                state_data = state_employee_service.check_all_directors_state_employment(dir_list)
                for sr in state_data.get("results", []):
                    if sr.get("is_state_employee"):
                        if _create_alert_if_new(
                            db, "director_state_employee", "CRITICAL",
                            "supplier", supplier.id, supplier.company_name,
                            f"Director {sr.get('full_name', 'Unknown')} is a State Employee",
                            f"Ongoing monitoring detected: Director {sr.get('full_name')} "
                            f"(ID: {sr.get('id_number')}) is employed at "
                            f"{sr.get('department', 'Unknown')}."
                        ):
                            alerts_created += 1

                # Re-check spouse state employment
                spouse_data = spouse_check_service.check_all_directors_spouses(dir_list)
                for sr in spouse_data.get("results", []):
                    if sr.get("is_state_employee"):
                        if _create_alert_if_new(
                            db, "spouse_state_employee", "HIGH",
                            "supplier", supplier.id, supplier.company_name,
                            f"Spouse of Director {sr.get('director_name', 'Unknown')} is a State Employee",
                            f"Ongoing monitoring detected: Spouse {sr.get('spouse_name')} of "
                            f"director {sr.get('director_name')} is employed at "
                            f"{sr.get('department', 'Unknown')}."
                        ):
                            alerts_created += 1

            # Re-check blacklist
            bl_data = blacklist_service.check_company_blacklist(supplier.registration_number)
            if bl_data.get("is_restricted") and not supplier.is_blacklisted:
                if _create_alert_if_new(
                    db, "company_blacklisted", "CRITICAL",
                    "supplier", supplier.id, supplier.company_name,
                    f"Company {supplier.company_name} added to NT Restricted List",
                    f"Ongoing monitoring detected: {supplier.company_name} "
                    f"({supplier.registration_number}) has been added to the "
                    f"National Treasury Restricted Supplier list."
                ):
                    alerts_created += 1
                supplier.is_blacklisted = True

            # Re-check judgments
            jd = judgment_service.check_company_judgments(supplier.registration_number)
            if jd["active_judgments"] > 0:
                if _create_alert_if_new(
                    db, "new_judgment", "HIGH",
                    "supplier", supplier.id, supplier.company_name,
                    f"Active judgment(s) found against {supplier.company_name}",
                    f"Ongoing monitoring detected: {jd['active_judgments']} active "
                    f"judgment(s) against {supplier.company_name} "
                    f"({supplier.registration_number})."
                ):
                    alerts_created += 1

        except Exception as e:
            logger.error(f"Error monitoring supplier {supplier.id}: {e}")

    return alerts_created


def monitor_employees(db):
    """Re-check all employees for changes."""
    employees = db.query(Employee).all()
    alerts_created = 0

    for employee in employees:
        try:
            # Re-check if employee has new companies
            companies = cipc_service.check_employee_companies(employee.id_number)
            active_companies = [
                c for c in companies
                if c.get("status") == "In Business" and c.get("director_status") == "Active"
            ]
            if active_companies:
                for c in active_companies:
                    if _create_alert_if_new(
                        db, "employee_active_directorship", "CRITICAL",
                        "employee", employee.id, employee.full_name,
                        f"Employee {employee.full_name} is an active director",
                        f"Ongoing monitoring detected: Municipal employee "
                        f"{employee.full_name} ({employee.department}) is an active "
                        f"{c.get('role', 'Director')} of {c['company_name']} "
                        f"({c['registration_number']})."
                    ):
                        alerts_created += 1

            # Re-check property transfers
            prop_data = property_service.check_property_transfers(employee.id_number)
            if prop_data["total_properties"] > 0:
                for p in prop_data.get("properties", []):
                    if _create_alert_if_new(
                        db, "employee_property_transfer", "MEDIUM",
                        "employee", employee.id, employee.full_name,
                        f"Property transfer to employee {employee.full_name}",
                        f"Ongoing monitoring detected: Property "
                        f"'{p['property_description']}' transferred to "
                        f"{employee.full_name}. Title deed: "
                        f"{p.get('title_deed_number', 'N/A')}."
                    ):
                        alerts_created += 1

        except Exception as e:
            logger.error(f"Error monitoring employee {employee.id}: {e}")

    return alerts_created


def run_monitoring_cycle():
    """Run a single monitoring cycle for all entities."""
    db = SessionLocal()
    try:
        logger.info(f"[{datetime.utcnow().isoformat()}] Starting monitoring cycle...")
        supplier_alerts = monitor_suppliers(db)
        employee_alerts = monitor_employees(db)
        db.commit()
        total = supplier_alerts + employee_alerts
        logger.info(
            f"[{datetime.utcnow().isoformat()}] Monitoring cycle complete. "
            f"New alerts: {total} (suppliers: {supplier_alerts}, employees: {employee_alerts})"
        )
        return total
    except Exception as e:
        logger.error(f"Monitoring cycle error: {e}")
        db.rollback()
        return 0
    finally:
        db.close()


def _scheduler_loop():
    """Background thread loop that runs monitoring at regular intervals."""
    global _scheduler_running
    logger.info(f"Monitoring scheduler started. Interval: {MONITORING_INTERVAL}s")
    while _scheduler_running:
        try:
            run_monitoring_cycle()
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
        # Sleep in small increments so we can stop quickly
        for _ in range(MONITORING_INTERVAL):
            if not _scheduler_running:
                break
            time.sleep(1)
    logger.info("Monitoring scheduler stopped.")


def start_scheduler():
    """Start the background monitoring scheduler."""
    global _scheduler_thread, _scheduler_running
    if _scheduler_running:
        return
    _scheduler_running = True
    _scheduler_thread = threading.Thread(target=_scheduler_loop, daemon=True)
    _scheduler_thread.start()
    logger.info("Background monitoring scheduler started.")


def stop_scheduler():
    """Stop the background monitoring scheduler."""
    global _scheduler_running
    _scheduler_running = False
    logger.info("Background monitoring scheduler stopping...")
