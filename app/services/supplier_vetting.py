"""
Supplier Vetting Pipeline.
Orchestrates all verification checks for a supplier/vendor.
"""

import json
from datetime import datetime
from sqlalchemy.orm import Session

from app.models.supplier import Supplier, Director
from app.models.vetting import VettingRequest, VettingResult
from app.models.alert import MonitoringAlert
from app.services import (
    cipc_service,
    director_service,
    state_employee_service,
    spouse_check_service,
    judgment_service,
    blacklist_service,
)


def run_supplier_vetting(db: Session, registration_number: str, user_id: int) -> VettingRequest:
    """
    Run the full supplier vetting pipeline:
    1. Company Registration Check (CIPC)
    2. Director Verification (3 levels)
    3. State Employee Check (for each director)
    4. Spouse State Employee Check (for each director)
    5. Judgment Check (company + directors)
    6. Blacklist Check (National Treasury)
    """
    # Step 1: Verify company registration
    company_data = cipc_service.verify_company_registration(registration_number)

    # Create or update supplier record
    supplier = db.query(Supplier).filter(
        Supplier.registration_number == registration_number
    ).first()

    if not supplier:
        supplier = Supplier(
            company_name=company_data.get("company_name", "Unknown"),
            registration_number=registration_number,
            trading_name=company_data.get("trading_name"),
            company_type=company_data.get("company_type"),
            company_status=company_data.get("status"),
            registration_date=datetime.strptime(
                company_data["registration_date"], "%Y-%m-%d"
            ) if company_data.get("registration_date") else None,
            physical_address=company_data.get("physical_address"),
        )
        db.add(supplier)
        db.flush()
    else:
        supplier.company_status = company_data.get("status", supplier.company_status)
        supplier.updated_at = datetime.utcnow()

    # Create vetting request
    vetting_request = VettingRequest(
        request_type="supplier",
        supplier_id=supplier.id,
        requested_by=user_id,
        status="in_progress",
    )
    db.add(vetting_request)
    db.flush()

    all_results = []
    risk_flags = []

    # Result 1: Company Registration
    result1 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="company_registration",
        check_status=company_data.get("check_status", "pass"),
        details=f"Company: {company_data.get('company_name', 'N/A')} | "
                f"Status: {company_data.get('status', 'N/A')} | "
                f"Type: {company_data.get('company_type', 'N/A')}",
        raw_data=company_data,
    )
    db.add(result1)
    all_results.append(result1)
    if company_data.get("check_status") == "fail":
        risk_flags.append("Company registration issue")

    # Step 2: Director Verification
    director_data = director_service.get_directors(registration_number)

    result2 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="directorships",
        check_status=director_data.get("check_status", "pass"),
        details=f"Total Directors: {director_data['total_directors']} | "
                f"Active: {director_data['active_count']} | "
                f"Resigned: {director_data['resigned_count']} | "
                f"Suspended: {director_data['suspended_count']}",
        raw_data=director_data,
    )
    db.add(result2)
    all_results.append(result2)

    # Save directors to DB
    db.query(Director).filter(Director.supplier_id == supplier.id).delete()
    directors_list = director_data.get("directors", [])

    for d in directors_list:
        director = Director(
            supplier_id=supplier.id,
            full_name=d["full_name"],
            id_number=d.get("id_number"),
            director_status=d.get("director_status"),
            directorship_type=d.get("directorship_type"),
            role=d.get("role"),
            level=d.get("level", 1),
        )
        db.add(director)

    db.flush()  # Ensure directors are persisted before subsequent queries

    if director_data.get("suspended_count", 0) > 0:
        risk_flags.append("Suspended director(s) found")

    # Step 3: State Employee Check
    state_data = state_employee_service.check_all_directors_state_employment(directors_list)

    result3 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="state_employee",
        check_status=state_data.get("check_status", "pass"),
        details=f"Conflicts found: {state_data['conflicts_found']} out of "
                f"{state_data['total_checked']} directors checked",
        raw_data=state_data,
    )
    db.add(result3)
    all_results.append(result3)

    if state_data["conflicts_found"] > 0:
        risk_flags.append(f"{state_data['conflicts_found']} director(s) employed by the State")
        # Update director records
        for sr in state_data["results"]:
            if sr.get("is_state_employee"):
                db_director = db.query(Director).filter(
                    Director.supplier_id == supplier.id,
                    Director.id_number == sr["id_number"]
                ).first()
                if db_director:
                    db_director.is_state_employee = True
                    db_director.state_department = sr.get("department")
                    db_director.state_employee_number = sr.get("employee_number")

                # Create alert
                alert = MonitoringAlert(
                    alert_type="director_state_employee",
                    severity="CRITICAL",
                    entity_type="supplier",
                    entity_id=supplier.id,
                    entity_name=supplier.company_name,
                    title=f"Director {sr.get('full_name', 'Unknown')} is a State Employee",
                    description=f"Director {sr.get('full_name')} (ID: {sr.get('id_number')}) "
                                f"is employed at {sr.get('department', 'Unknown')} as "
                                f"{sr.get('position', 'Unknown')}. "
                                f"Employee No: {sr.get('employee_number', 'N/A')}",
                )
                db.add(alert)

    # Step 4: Spouse Check
    spouse_data = spouse_check_service.check_all_directors_spouses(directors_list)

    result4 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="spouse_check",
        check_status=spouse_data.get("check_status", "pass"),
        details=f"Spouse conflicts found: {spouse_data['conflicts_found']} out of "
                f"{spouse_data['total_checked']} directors checked",
        raw_data=spouse_data,
    )
    db.add(result4)
    all_results.append(result4)

    if spouse_data["conflicts_found"] > 0:
        risk_flags.append(f"{spouse_data['conflicts_found']} director spouse(s) employed by the State")
        for sr in spouse_data["results"]:
            if sr.get("is_state_employee"):
                db_director = db.query(Director).filter(
                    Director.supplier_id == supplier.id,
                    Director.id_number == sr.get("director_id_number")
                ).first()
                if db_director:
                    db_director.spouse_is_state_employee = True
                    db_director.spouse_name = sr.get("spouse_name")
                    db_director.spouse_department = sr.get("department")

                alert = MonitoringAlert(
                    alert_type="spouse_state_employee",
                    severity="HIGH",
                    entity_type="supplier",
                    entity_id=supplier.id,
                    entity_name=supplier.company_name,
                    title=f"Spouse of Director {sr.get('director_name', 'Unknown')} is a State Employee",
                    description=f"Spouse {sr.get('spouse_name')} of director "
                                f"{sr.get('director_name')} is employed at "
                                f"{sr.get('department', 'Unknown')} as {sr.get('position', 'Unknown')}.",
                )
                db.add(alert)

    # Step 5: Judgment Check (company-level)
    judgment_data = judgment_service.check_company_judgments(registration_number)

    result5 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="judgments",
        check_status=judgment_data.get("check_status", "pass"),
        details=f"Total judgments: {judgment_data['total_judgments']} | "
                f"Active: {judgment_data['active_judgments']}",
        raw_data=judgment_data,
    )
    db.add(result5)
    all_results.append(result5)

    if judgment_data["active_judgments"] > 0:
        risk_flags.append(f"{judgment_data['active_judgments']} active judgment(s) against company")

    # Step 5b: Judgment Check (director-level — each director individually)
    director_judgment_flags = 0
    director_judgment_details = []
    for d in directors_list:
        if d.get("id_number"):
            pj = judgment_service.check_person_judgments(d["id_number"])
            if pj["total_judgments"] > 0:
                director_judgment_flags += pj["active_judgments"]
                director_judgment_details.append({
                    "director": d["full_name"],
                    "id_number": d["id_number"],
                    **pj,
                })
                if pj["active_judgments"] > 0:
                    db_director = db.query(Director).filter(
                        Director.supplier_id == supplier.id,
                        Director.id_number == d["id_number"]
                    ).first()
                    if db_director:
                        db_director.has_judgments = True
                        db_director.judgment_details = pj["judgments"][0].get("description", "")

    if director_judgment_details:
        result5b = VettingResult(
            vetting_request_id=vetting_request.id,
            check_type="director_judgments",
            check_status="fail" if director_judgment_flags > 0 else "warning",
            details=f"Director judgments: {director_judgment_flags} active across "
                    f"{len(director_judgment_details)} director(s)",
            raw_data={"director_judgments": director_judgment_details},
        )
        db.add(result5b)
        all_results.append(result5b)
        if director_judgment_flags > 0:
            risk_flags.append(f"{director_judgment_flags} active judgment(s) against director(s)")

    # Step 6: Blacklist Check (company-level)
    blacklist_data = blacklist_service.check_company_blacklist(registration_number)

    result6 = VettingResult(
        vetting_request_id=vetting_request.id,
        check_type="blacklist",
        check_status=blacklist_data.get("check_status", "pass"),
        details="RESTRICTED" if blacklist_data.get("is_restricted") else "Not restricted",
        raw_data=blacklist_data,
    )
    db.add(result6)
    all_results.append(result6)

    if blacklist_data.get("is_restricted"):
        risk_flags.append("Company is on National Treasury restricted supplier list")
        supplier.is_blacklisted = True

    # Step 6b: Blacklist Check (director-level — each director individually)
    director_blacklist_flags = 0
    director_blacklist_details = []
    for d in directors_list:
        if d.get("id_number"):
            pb = blacklist_service.check_person_blacklist(d["id_number"])
            if pb.get("is_restricted"):
                director_blacklist_flags += 1
                director_blacklist_details.append({
                    "director": d["full_name"],
                    "id_number": d["id_number"],
                    **pb,
                })
                alert = MonitoringAlert(
                    alert_type="director_blacklisted",
                    severity="CRITICAL",
                    entity_type="supplier",
                    entity_id=supplier.id,
                    entity_name=supplier.company_name,
                    title=f"Director {d['full_name']} is on NT Restricted List",
                    description=f"Director {d['full_name']} (ID: {d.get('id_number')}) "
                                f"is on the National Treasury Restricted Supplier list. "
                                f"Reason: {pb.get('reason', 'N/A')}. "
                                f"Reference: {pb.get('reference', 'N/A')}",
                )
                db.add(alert)

    if director_blacklist_details:
        result6b = VettingResult(
            vetting_request_id=vetting_request.id,
            check_type="director_blacklist",
            check_status="fail",
            details=f"{director_blacklist_flags} director(s) on NT Restricted List",
            raw_data={"director_blacklist": director_blacklist_details},
        )
        db.add(result6b)
        all_results.append(result6b)
        risk_flags.append(f"{director_blacklist_flags} director(s) on National Treasury restricted list")

    # Calculate overall risk level and CAAT score (weighted per check type)
    # Weights aligned with AGSA CAAT methodology — higher-risk checks carry more weight
    CAAT_WEIGHTS = {
        "company_registration": 10,
        "directorships": 10,
        "state_employee": 25,       # Highest risk — direct conflict of interest
        "spouse_check": 20,          # High risk — indirect conflict
        "judgments": 10,
        "director_judgments": 10,
        "blacklist": 15,             # Critical — NT restriction
        "director_blacklist": 15,
    }
    caat_score = 100
    for r in all_results:
        weight = CAAT_WEIGHTS.get(r.check_type, 10)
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

    # Update records
    vetting_request.status = "completed"
    vetting_request.risk_level = risk_level
    vetting_request.caat_score = caat_score
    vetting_request.completed_at = datetime.utcnow()
    vetting_request.summary = "; ".join(risk_flags) if risk_flags else "No conflicts detected"

    supplier.risk_level = risk_level

    db.commit()
    db.refresh(vetting_request)

    return vetting_request
