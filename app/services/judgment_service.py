"""
Mock Judgment Verification Service.
Checks if there are any court judgments against vendors or persons.
"""

from datetime import datetime

# Mock judgment records
COMPANY_JUDGMENTS = {
    "2012/333444/07": [
        {
            "case_number": "EC/2023/HC/1234",
            "court": "Eastern Cape High Court",
            "date": "2023-05-15",
            "type": "Civil",
            "amount": "R 2,500,000.00",
            "status": "Active",
            "description": "Breach of contract - failure to deliver ICT services as per SLA",
            "plaintiff": "Nelson Mandela Bay Municipality",
        }
    ],
    "2008/777888/23": [
        {
            "case_number": "EC/2021/MC/5678",
            "court": "Gqeberha Magistrate Court",
            "date": "2021-11-20",
            "type": "Civil",
            "amount": "R 450,000.00",
            "status": "Satisfied",
            "description": "Outstanding payment dispute",
            "plaintiff": "ABC Suppliers (Pty) Ltd",
        }
    ],
}

PERSON_JUDGMENTS = {
    "7508055800096": [
        {
            "case_number": "EC/2022/HC/9012",
            "court": "Eastern Cape High Court",
            "date": "2022-08-10",
            "type": "Criminal",
            "status": "Active",
            "description": "Fraud and corruption related to tender manipulation",
        }
    ],
}


def check_company_judgments(registration_number: str) -> dict:
    """
    Check for judgments against a company.
    """
    judgments = COMPANY_JUDGMENTS.get(registration_number, [])
    active_judgments = [j for j in judgments if j.get("status") == "Active"]

    if active_judgments:
        check_status = "fail"
    elif judgments:
        check_status = "warning"
    else:
        check_status = "pass"

    return {
        "registration_number": registration_number,
        "judgments": judgments,
        "total_judgments": len(judgments),
        "active_judgments": len(active_judgments),
        "check_status": check_status,
        "verification_date": datetime.utcnow().isoformat(),
    }


def check_person_judgments(id_number: str) -> dict:
    """
    Check for judgments against a person.
    """
    judgments = PERSON_JUDGMENTS.get(id_number, [])
    active_judgments = [j for j in judgments if j.get("status") == "Active"]

    if active_judgments:
        check_status = "fail"
    elif judgments:
        check_status = "warning"
    else:
        check_status = "pass"

    return {
        "id_number": id_number,
        "judgments": judgments,
        "total_judgments": len(judgments),
        "active_judgments": len(active_judgments),
        "check_status": check_status,
        "verification_date": datetime.utcnow().isoformat(),
    }
