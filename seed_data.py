"""
Comprehensive seed script for SBDM Conflict of Interest Vetting & Monitoring System.
Creates users, then runs actual vetting pipelines on all sample data
to populate suppliers, employees, directors, vetting requests, results, and alerts.

Run:  python seed_data.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bcrypt as _bcrypt
from datetime import datetime, timedelta
from app.database import engine, SessionLocal, Base
from app.models.user import User
from app.models.supplier import Supplier, Director
from app.models.employee import Employee, EmployeeCompany, EmployeeProperty
from app.models.vetting import VettingRequest, VettingResult
from app.models.alert import MonitoringAlert


def hash_password(password: str) -> str:
    return _bcrypt.hashpw(password.encode("utf-8"), _bcrypt.gensalt()).decode("utf-8")


def seed(force=False):
    """
    Seed the database with demo data.
    If force=True, drops and recreates all tables.
    Otherwise, only seeds if the users table is empty.
    """
    if force:
        Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    # Skip seeding if data already exists (unless force=True)
    if not force and db.query(User).first() is not None:
        print("Database already seeded. Skipping.")
        db.close()
        return

    try:
        # =========================================================
        # 1. CREATE USERS
        # =========================================================
        admin = User(
            username="admin",
            email="admin@sbdm.co.za",
            full_name="System Administrator",
            hashed_password=hash_password("admin123"),
            role="admin",
            department="ICT",
        )
        db.add(admin)

        scm_officer1 = User(
            username="knotshulwana",
            email="knotshulwana@sbdm.co.za",
            full_name="Khanyisile Notshulwana",
            hashed_password=hash_password("scm123"),
            role="scm_officer",
            department="Supply Chain Management",
        )
        db.add(scm_officer1)

        scm_officer2 = User(
            username="tmbukushe",
            email="tmbukushe@sbdm.co.za",
            full_name="Themba Mbukushe",
            hashed_password=hash_password("scm123"),
            role="scm_officer",
            department="Supply Chain Management",
        )
        db.add(scm_officer2)

        db.flush()
        admin_id = admin.id
        scm1_id = scm_officer1.id
        scm2_id = scm_officer2.id

        print("Users created.")

        # =========================================================
        # 2. RUN SUPPLIER VETTING PIPELINES
        # =========================================================
        from app.services.supplier_vetting import run_supplier_vetting

        supplier_reg_numbers = [
            "2015/123456/07",  # Mzansi Tech - director is state employee -> RED
            "2018/654321/07",  # EC Digital - clean -> GREEN
            "2012/333444/07",  # Sunrise Analytics - blacklisted + judgments + liquidation -> RED
            "2020/555666/07",  # Ubuntu Verify - spouse conflict -> AMBER/RED
            "2019/999000/07",  # Inkanyezi Gov - clean -> GREEN
            "2005/444555/07",  # Frontier Logistics - liquidated -> status fail
            "2011/666777/07",  # Algoa Bay Trading - voluntary liquidation
            "2009/888999/23",  # Kowie Services - deregistration final
            "2016/222333/21",  # Karoo Digital - conversion CC to CO
            "2010/111222/23",  # Phakama Consulting CC
            "2008/777888/23",  # Ngwenya Holdings - deregistration in progress + judgment
        ]

        # Assign different users and stagger dates for realism
        user_ids = [admin_id, scm1_id, scm2_id]
        base_date = datetime.utcnow() - timedelta(days=85)

        print("\nRunning supplier vettings...")
        for i, reg_num in enumerate(supplier_reg_numbers):
            uid = user_ids[i % 3]
            vr = run_supplier_vetting(db, reg_num, uid)
            # Backdate the created_at for spread across time range
            days_offset = i * 7
            vr.created_at = base_date + timedelta(days=days_offset)
            if vr.completed_at:
                vr.completed_at = vr.created_at + timedelta(minutes=2)
            db.commit()
            risk = vr.risk_level or "N/A"
            score = vr.caat_score if vr.caat_score is not None else "N/A"
            print(f"  [{risk:>5}] CAAT={str(score):>3}  {reg_num}")

        # =========================================================
        # 3. RUN EMPLOYEE VETTING PIPELINES
        # =========================================================
        from app.services.employee_vetting import run_employee_vetting

        employee_data = [
            {
                "id_number": "8501015800085",
                "full_name": "Sipho Nkosi",
                "department": "Finance",
                "position": "Senior Accountant",
            },
            {
                "id_number": "9002025800086",
                "full_name": "Mandla Khumalo",
                "department": "Infrastructure",
                "position": "Project Manager",
            },
            {
                "id_number": "7803035800087",
                "full_name": "Nomvula Mabaso",
                "department": "Community Services",
                "position": "Community Development Officer",
            },
            {
                "id_number": "8205045800088",
                "full_name": "Themba Dube",
                "department": "Corporate Services",
                "position": "HR Manager",
            },
        ]

        print("\nRunning employee vettings...")
        for i, emp in enumerate(employee_data):
            uid = user_ids[i % 3]
            vr = run_employee_vetting(
                db,
                emp["id_number"],
                emp["full_name"],
                emp["department"],
                emp["position"],
                uid,
            )
            days_offset = (len(supplier_reg_numbers) + i) * 5
            vr.created_at = base_date + timedelta(days=days_offset)
            if vr.completed_at:
                vr.completed_at = vr.created_at + timedelta(minutes=1)
            db.commit()
            risk = vr.risk_level or "N/A"
            score = vr.caat_score if vr.caat_score is not None else "N/A"
            print(
                f"  [{risk:>5}] CAAT={str(score):>3}  {emp['full_name']} ({emp['id_number']})"
            )

        # =========================================================
        # 4. ADD SOME EXTRA HISTORICAL ALERTS (resolved and unresolved)
        # =========================================================
        extra_alerts = [
            MonitoringAlert(
                alert_type="company_status_change",
                severity="HIGH",
                entity_type="supplier",
                entity_id=1,
                entity_name="Mzansi Tech Solutions (Pty) Ltd",
                title="Company status changed to 'Under Investigation'",
                description="CIPC records indicate Mzansi Tech Solutions status changed. "
                "Previous status: In Business. Monitoring flagged for review.",
                is_read=True,
                is_resolved=True,
                resolved_by=admin_id,
                resolved_at=datetime.utcnow() - timedelta(days=30),
                created_at=datetime.utcnow() - timedelta(days=45),
            ),
            MonitoringAlert(
                alert_type="new_judgment",
                severity="HIGH",
                entity_type="supplier",
                entity_id=3,
                entity_name="Sunrise Data Analytics (Pty) Ltd",
                title="New judgment registered against company",
                description="A new civil judgment (R 1,200,000) was registered against "
                "Sunrise Data Analytics by Eastern Cape High Court. "
                "Case: EC/2024/HC/4567. Reason: Breach of SLA.",
                is_read=True,
                is_resolved=False,
                created_at=datetime.utcnow() - timedelta(days=20),
            ),
            MonitoringAlert(
                alert_type="company_status_change",
                severity="CRITICAL",
                entity_type="supplier",
                entity_id=6,
                entity_name="Frontier Logistics (Pty) Ltd",
                title="Supplier liquidation confirmed",
                description="CIPC confirmed Frontier Logistics (Pty) Ltd has been fully "
                "liquidated. All active contracts must be reviewed immediately.",
                is_read=False,
                is_resolved=False,
                created_at=datetime.utcnow() - timedelta(days=10),
            ),
            MonitoringAlert(
                alert_type="director_state_employee",
                severity="CRITICAL",
                entity_type="supplier",
                entity_id=10,
                entity_name="Phakama Consulting CC",
                title="Director David Botha employed at National Treasury",
                description="Level 2 director David Botha (ID: 7006045800095) confirmed as "
                "Deputy Director - SCM at National Treasury. Employee No: NT-2015-5678. "
                "Direct conflict of interest with SBDM procurement.",
                is_read=True,
                is_resolved=False,
                created_at=datetime.utcnow() - timedelta(days=5),
            ),
            MonitoringAlert(
                alert_type="new_property_transfer",
                severity="MEDIUM",
                entity_type="employee",
                entity_id=2,
                entity_name="Mandla Khumalo",
                title="Large property transfer detected",
                description="Property valued at R 4,500,000 transferred to Mandla Khumalo. "
                "Title deed T67890/2024 registered at Summerstrand, Gqeberha. "
                "Employee earns R 620,000 p.a. — possible lifestyle audit trigger.",
                is_read=False,
                is_resolved=False,
                created_at=datetime.utcnow() - timedelta(days=3),
            ),
            MonitoringAlert(
                alert_type="spouse_state_employee",
                severity="HIGH",
                entity_type="supplier",
                entity_id=4,
                entity_name="Ubuntu Verification Systems (Pty) Ltd",
                title="Spouse of director Lindiwe Ngcobo is state employee",
                description="Sifiso Ngcobo, spouse of director Lindiwe Ngcobo (Ubuntu Verify), "
                "is employed at Eastern Cape Provincial Legislature as Committee Coordinator. "
                "Employee No: ECPL-2018-0321.",
                is_read=True,
                is_resolved=True,
                resolved_by=scm1_id,
                resolved_at=datetime.utcnow() - timedelta(days=15),
                created_at=datetime.utcnow() - timedelta(days=40),
            ),
            MonitoringAlert(
                alert_type="new_directorship",
                severity="CRITICAL",
                entity_type="employee",
                entity_id=1,
                entity_name="Sipho Nkosi",
                title="Employee Sipho Nkosi registered as new director",
                description="Municipal employee Sipho Nkosi (Finance Department, Senior Accountant) "
                "has been registered as a director of a new company: Nkosi Investments (Pty) Ltd "
                "(2025/111222/07). This requires immediate SCM review.",
                is_read=False,
                is_resolved=False,
                created_at=datetime.utcnow() - timedelta(days=1),
            ),
        ]

        for alert in extra_alerts:
            db.add(alert)

        db.commit()
        print(f"\n{len(extra_alerts)} additional alerts created.")

        # =========================================================
        # 5. SUMMARY
        # =========================================================
        supplier_count = db.query(Supplier).count()
        employee_count = db.query(Employee).count()
        director_count = db.query(Director).count()
        vetting_count = (
            db.query(VettingRequest)
            .filter(VettingRequest.status == "completed")
            .count()
        )
        result_count = db.query(VettingResult).count()
        alert_count = db.query(MonitoringAlert).count()
        unresolved = (
            db.query(MonitoringAlert)
            .filter(MonitoringAlert.is_resolved == False)
            .count()
        )

        print("\n" + "=" * 60)
        print("  SEED COMPLETE — Database Summary")
        print("=" * 60)
        print(f"  Users:              3")
        print(f"  Suppliers:          {supplier_count}")
        print(f"  Directors:          {director_count}")
        print(f"  Employees:          {employee_count}")
        print(f"  Vetting Requests:   {vetting_count}")
        print(f"  Vetting Results:    {result_count}")
        print(f"  Monitoring Alerts:  {alert_count}  ({unresolved} unresolved)")
        print("=" * 60)
        print()
        print("Login credentials:")
        print("  Admin:       admin / admin123")
        print("  SCM Officer: knotshulwana / scm123")
        print("  SCM Officer: tmbukushe / scm123")
        print()
        print("Sample registration numbers for live vetting:")
        print("  2015/123456/07  - Mzansi Tech (Director is state employee)")
        print("  2018/654321/07  - EC Digital (Clean)")
        print("  2012/333444/07  - Sunrise Analytics (Blacklisted + Judgments)")
        print("  2020/555666/07  - Ubuntu Verify (Spouse is state employee)")
        print("  2019/999000/07  - Inkanyezi Gov (Clean)")
        print()
        print("Sample ID numbers for live employee vetting:")
        print("  8501015800085 - Sipho Nkosi (Has company + property)")
        print("  9002025800086 - Mandla Khumalo (Multiple companies + properties)")
        print("  7803035800087 - Nomvula Mabaso (Clean)")
        print("  8205045800088 - Themba Dube (Clean)")

    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
        import traceback

        traceback.print_exc()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed(force=True)
