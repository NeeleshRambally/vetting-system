"""
Employee Vetting Pipeline.
Orchestrates all verification checks for a municipal employee.
"""

import json
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.employee import Employee, EmployeeCompany, EmployeeProperty
from app.models.vetting import VettingRequest, VettingResult
from app.models.alert import MonitoringAlert
from app.services import (
    cipc_service,
    director_service,
    property_service,
)


def run_employee_vetting(db: Session, id_number: str, full_name: str,
                          department: str, position: str, user_id: int) -> VettingRequest:
    """
    Run the full employee vetting pipeline:
    1. Company Registration Check (does employee own/direct companies?)
    2. Directorship Check (3 levels deep)
    3. Property Transfer Check
    """
    # Create or update employee record
    employee = db.query(Employee).filter(Employee.id_number == id_number).first()

    if not employee:
        employee = Employee(
            full_name=full_name,
            id_number=id_number,
            department=department,
            position=position,
        )
        db.add(employee)
        db.flush()
    else:
        employee.full_name = full_name
        employee.department = department
        employee.position = position
        employee.updated_at = datetime.utcnow()

    # Create vetting request
    vetting_request = VettingRequest(
        request_type="employee",
        employee_id=employee.id,
        requested_by=user_id,
        status="in_progress",
    )
    db.add(vetting_request)
    db.flush()

    all_results = []
    risk_flags = []

    # Step 1: Check if employee has registered companies
    companies = cipc_service.check_employee_companies(id_number)

    companies_detail = f"Companies found: {len(companies)}"
    if companies:
        names = [c["company_name"] for c in companies]
        companies_detail += f" - {', '.join(names)}"

    check_status_companies = "fail" if any(
        c.get("status") == "In Business" and c.get("director_status") == "Active"
        for c in companies
    ) else ("warning" if companies else "pass")

    result1 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="company_registration",
        check_status=check_status_companies,
        details=companies_detail,
        raw_data={"companies": companies},
    )
    db.add(result1)
    all_results.append(result1)

    # Save employee companies
    db.query(EmployeeCompany).filter(EmployeeCompany.employee_id == employee.id).delete()
    for c in companies:
        ec = EmployeeCompany(
            employee_id=employee.id,
            company_name=c["company_name"],
            registration_number=c["registration_number"],
            company_status=c.get("status"),
            director_status=c.get("director_status"),
            directorship_type=c.get("directorship_type"),
            role=c.get("role"),
            level=c.get("level", 1),
        )
        db.add(ec)

    if check_status_companies == "fail":
        risk_flags.append(f"Employee is an active director in {len([c for c in companies if c.get('director_status') == 'Active'])} company(ies)")

        for c in companies:
            if c.get("status") == "In Business" and c.get("director_status") == "Active":
                alert = MonitoringAlert(
                    alert_type="new_directorship",
                    severity="CRITICAL",
                    entity_type="employee",
                    entity_id=employee.id,
                    entity_name=employee.full_name,
                    title=f"Employee {full_name} is an active director",
                    description=f"Municipal employee {full_name} ({department}) "
                                f"is an active {c.get('role', 'Director')} of "
                                f"{c['company_name']} ({c['registration_number']}). "
                                f"Company status: {c.get('status')}",
                )
                db.add(alert)

    # Step 2: Directorship checks for each company found
    all_directorship_info = []
    for c in companies:
        dir_data = director_service.get_directors(c["registration_number"])
        all_directorship_info.append({
            "company": c["company_name"],
            "registration": c["registration_number"],
            **dir_data,
        })

    result2 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="directorships",
        check_status="warning" if companies else "pass",
        details=f"Directorship analysis completed for {len(companies)} company(ies)",
        raw_data={"directorship_info": all_directorship_info},
    )
    db.add(result2)
    all_results.append(result2)

    # Step 3: Property Transfer Check
    property_data = property_service.check_property_transfers(id_number)

    result3 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="property_transfer",
        check_status=property_data.get("check_status", "pass"),
        details=f"Properties found: {property_data['total_properties']}",
        raw_data=property_data,
    )
    db.add(result3)
    all_results.append(result3)

    # Save employee properties
    db.query(EmployeeProperty).filter(EmployeeProperty.employee_id == employee.id).delete()
    for p in property_data.get("properties", []):
        ep = EmployeeProperty(
            employee_id=employee.id,
            property_description=p["property_description"],
            property_address=p.get("property_address"),
            transfer_date=datetime.strptime(p["transfer_date"], "%Y-%m-%d") if p.get("transfer_date") else None,
            title_deed_number=p.get("title_deed_number"),
        )
        db.add(ep)

    if property_data["total_properties"] > 0:
        risk_flags.append(f"{property_data['total_properties']} property transfer(s) detected")

        for p in property_data.get("properties", []):
            alert = MonitoringAlert(
                alert_type="new_property_transfer",
                severity="MEDIUM",
                entity_type="employee",
                entity_id=employee.id,
                entity_name=employee.full_name,
                title=f"Property transfer to employee {full_name}",
                description=f"Property: {p['property_description']} transferred on "
                            f"{p.get('transfer_date', 'N/A')}. "
                            f"Title deed: {p.get('title_deed_number', 'N/A')}",
            )
            db.add(alert)

    # Calculate risk level and CAAT score (weighted per check type)
    # Weights aligned with AGSA CAAT methodology
    CAAT_WEIGHTS = {
        "company_registration": 35,  # Highest risk — employee owns an active company
        "directorships": 30,         # High risk — directorship depth/complexity
        "property_transfer": 20,     # Medium risk — unusual property transfers
    }
    caat_score = 100
    for r in all_results:
        weight = CAAT_WEIGHTS.get(r.check_type, 15)
        if r.check_status == "fail":
            caat_score -= weight
        elif r.check_status == "warning":
            caat_score -= int(weight * 0.4)
    caat_score = max(0, min(100, caat_score))

    if caat_score <= 39:
        risk_level = "RED"
    elif caat_score <= 69:
        risk_level = "AMBER"
    else:
        risk_level = "GREEN"

    vetting_request.status = "completed"
    vetting_request.risk_level = risk_level
    vetting_request.caat_score = caat_score
    vetting_request.completed_at = datetime.utcnow()
    vetting_request.summary = "; ".join(risk_flags) if risk_flags else "No conflicts detected"

    employee.risk_level = risk_level

    db.commit()
    db.refresh(vetting_request)

    return vetting_request
