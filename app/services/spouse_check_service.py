"""
Mock Spouse Verification Service.
Checks if any director's spouse is employed by the state.
"""

from datetime import datetime

# Mock spouse database linked to director ID numbers
SPOUSE_DATA = {
    "8702025800090": {
        "director_name": "Thandi Moyo",
        "spouse_name": "Vusi Moyo",
        "spouse_id_number": "8601025800110",
        "is_state_employee": True,
        "department": "Sarah Baartman District Municipality",
        "position": "SCM Clerk",
        "employee_number": "SBDM-2020-0789",
    },
    "8809065800097": {
        "director_name": "Lindiwe Ngcobo",
        "spouse_name": "Sifiso Ngcobo",
        "spouse_id_number": "8705035800111",
        "is_state_employee": True,
        "department": "Eastern Cape Provincial Legislature",
        "position": "Committee Coordinator",
        "employee_number": "ECPL-2018-0321",
    },
    "8203015800092": {
        "director_name": "Nomsa Dlamini",
        "spouse_name": "John Dlamini",
        "spouse_id_number": "8004045800112",
        "is_state_employee": False,
    },
}


def check_director_spouse(director_id_number: str, director_name: str = "") -> dict:
    """
    Check if a director's spouse is a state employee.
    """
    if director_id_number in SPOUSE_DATA:
        record = SPOUSE_DATA[director_id_number].copy()
        record["director_id_number"] = director_id_number
        record["verification_date"] = datetime.utcnow().isoformat()

        if record.get("is_state_employee"):
            record["check_status"] = "fail"
            record["conflict_type"] = "Spouse of Director is employed by the State"
        else:
            record["check_status"] = "pass"

        return record

    return {
        "director_id_number": director_id_number,
        "director_name": director_name,
        "spouse_name": None,
        "is_state_employee": False,
        "check_status": "pass",
        "verification_date": datetime.utcnow().isoformat(),
    }


def check_all_directors_spouses(directors: list) -> dict:
    """
    Check all directors' spouses for state employment.
    """
    results = []
    conflicts_found = 0

    for director in directors:
        result = check_director_spouse(
            director.get("id_number", ""),
            director.get("full_name", "")
        )
        results.append(result)

        if result.get("is_state_employee"):
            conflicts_found += 1

    return {
        "results": results,
        "conflicts_found": conflicts_found,
        "total_checked": len(directors),
        "check_status": "pass" if conflicts_found == 0 else "fail",
        "verification_date": datetime.utcnow().isoformat(),
    }
