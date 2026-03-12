"""
Mock National Treasury Blacklist / Restricted Supplier Service.
Checks if a company or person is on the National Treasury's restricted supplier database.
"""

from datetime import datetime

# Mock restricted supplier database
RESTRICTED_COMPANIES = {
    "2012/333444/07": {
        "company_name": "Sunrise Data Analytics (Pty) Ltd",
        "restriction_date": "2023-09-01",
        "restriction_end": "2028-09-01",
        "reason": "Fraud and corruption in tender process - Section 29 of PRECCA",
        "imposing_institution": "National Treasury",
        "reference": "NT/REST/2023/456",
    },
}

RESTRICTED_PERSONS = {
    "7508055800096": {
        "full_name": "Peter Joubert",
        "restriction_date": "2023-09-01",
        "restriction_end": "2033-09-01",
        "reason": "Convicted of tender fraud - 10 year restriction",
        "imposing_institution": "Eastern Cape High Court / National Treasury",
        "reference": "NT/REST/2023/457",
    },
}


def check_company_blacklist(registration_number: str) -> dict:
    """
    Check if a company is on the National Treasury restricted supplier database.
    """
    if registration_number in RESTRICTED_COMPANIES:
        record = RESTRICTED_COMPANIES[registration_number].copy()
        record["registration_number"] = registration_number
        record["is_restricted"] = True
        record["check_status"] = "fail"
        record["verification_date"] = datetime.utcnow().isoformat()
        return record

    return {
        "registration_number": registration_number,
        "is_restricted": False,
        "check_status": "pass",
        "verification_date": datetime.utcnow().isoformat(),
    }


def check_person_blacklist(id_number: str) -> dict:
    """
    Check if a person is on the restricted database.
    """
    if id_number in RESTRICTED_PERSONS:
        record = RESTRICTED_PERSONS[id_number].copy()
        record["id_number"] = id_number
        record["is_restricted"] = True
        record["check_status"] = "fail"
        record["verification_date"] = datetime.utcnow().isoformat()
        return record

    return {
        "id_number": id_number,
        "is_restricted": False,
        "check_status": "pass",
        "verification_date": datetime.utcnow().isoformat(),
    }
