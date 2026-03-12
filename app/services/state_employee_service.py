"""
Mock State Employee Verification Service.
Simulates cross-referencing directors/persons against state employee databases.
Aligns with AGSA CAAT (Computer Assisted Audit Technique) scoring.
"""

from datetime import datetime

# Mock state employee database
STATE_EMPLOYEES = {
    "8501015800085": {
        "full_name": "Sipho Nkosi",
        "is_state_employee": True,
        "department": "Sarah Baartman District Municipality",
        "position": "Senior Accountant - Finance Department",
        "employee_number": "SBDM-2019-0456",
        "employment_start": "2019-03-01",
    },
    "7905035800091": {
        "full_name": "James van der Merwe",
        "is_state_employee": True,
        "department": "Eastern Cape Department of Public Works",
        "position": "Project Manager",
        "employee_number": "ECDPW-2017-1234",
        "employment_start": "2017-06-15",
    },
    "7006045800095": {
        "full_name": "David Botha",
        "is_state_employee": True,
        "department": "National Treasury",
        "position": "Deputy Director - SCM",
        "employee_number": "NT-2015-5678",
        "employment_start": "2015-01-10",
    },
    "8606105800101": {
        "full_name": "Ayanda Mkhize",
        "is_state_employee": False,
    },
    "8908115800102": {
        "full_name": "Fatima Hassan",
        "is_state_employee": False,
    },
}


def check_state_employee(id_number: str, full_name: str = "") -> dict:
    """
    Check if a person is a state employee.
    Returns employment details if found.
    """
    if id_number in STATE_EMPLOYEES:
        record = STATE_EMPLOYEES[id_number].copy()
        record["id_number"] = id_number
        record["verification_date"] = datetime.utcnow().isoformat()

        if record["is_state_employee"]:
            record["check_status"] = "fail"  # This IS a conflict
            record["conflict_type"] = "Director is employed by the State"
        else:
            record["check_status"] = "pass"

        return record

    # Person not in database - assume not a state employee
    return {
        "id_number": id_number,
        "full_name": full_name,
        "is_state_employee": False,
        "check_status": "pass",
        "verification_date": datetime.utcnow().isoformat(),
    }


def check_all_directors_state_employment(directors: list) -> dict:
    """
    Check all directors of a company for state employment.
    Returns aggregated results with CAAT score alignment.
    """
    results = []
    conflicts_found = 0

    for director in directors:
        result = check_state_employee(
            director.get("id_number", ""),
            director.get("full_name", "")
        )
        result["director_level"] = director.get("level", 1)
        result["director_role"] = director.get("role", "Unknown")
        results.append(result)

        if result.get("is_state_employee"):
            conflicts_found += 1

    overall_status = "pass" if conflicts_found == 0 else "fail"

    return {
        "results": results,
        "conflicts_found": conflicts_found,
        "total_checked": len(directors),
        "check_status": overall_status,
        "verification_date": datetime.utcnow().isoformat(),
    }
