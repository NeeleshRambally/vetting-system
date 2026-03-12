"""
Mock CIPC (Companies and Intellectual Property Commission) Service.
Simulates company registration verification against the CIPC database.
"""

import random
from datetime import datetime, timedelta

# Mock database of known companies (simulating CIPC registry)
MOCK_COMPANIES = {
    "2015/123456/07": {
        "company_name": "Mzansi Tech Solutions (Pty) Ltd",
        "trading_name": "Mzansi Tech",
        "company_type": "Private Company",
        "status": "In Business",
        "registration_date": "2015-03-15",
        "physical_address": "45 Main Road, Gqeberha, 6001",
    },
    "2018/654321/07": {
        "company_name": "Eastern Cape Digital Services (Pty) Ltd",
        "trading_name": "EC Digital",
        "company_type": "Private Company",
        "status": "In Business",
        "registration_date": "2018-07-22",
        "physical_address": "12 Heugh Road, Walmer, Gqeberha, 6070",
    },
    "2010/111222/23": {
        "company_name": "Phakama Consulting CC",
        "trading_name": "Phakama Consulting",
        "company_type": "Close Corporation",
        "status": "In Business",
        "registration_date": "2010-01-10",
        "physical_address": "88 Circular Drive, Lorraine, Gqeberha, 6025",
    },
    "2012/333444/07": {
        "company_name": "Sunrise Data Analytics (Pty) Ltd",
        "trading_name": "Sunrise Analytics",
        "company_type": "Private Company",
        "status": "In Liquidation",
        "registration_date": "2012-11-05",
        "physical_address": "7 Beach Road, Summerstrand, Gqeberha, 6001",
    },
    "2020/555666/07": {
        "company_name": "Ubuntu Verification Systems (Pty) Ltd",
        "trading_name": "Ubuntu Verify",
        "company_type": "Private Company",
        "status": "In Business",
        "registration_date": "2020-02-28",
        "physical_address": "32 Govan Mbeki Avenue, Central, Gqeberha, 6001",
    },
    "2008/777888/23": {
        "company_name": "Ngwenya Holdings CC",
        "trading_name": "Ngwenya Group",
        "company_type": "Close Corporation",
        "status": "Deregistration in Progress",
        "registration_date": "2008-06-14",
        "physical_address": "15 Ring Road, Greenacres, Gqeberha, 6057",
    },
    "2019/999000/07": {
        "company_name": "Inkanyezi Governance Solutions (Pty) Ltd",
        "trading_name": "Inkanyezi Gov",
        "company_type": "Private Company",
        "status": "In Business",
        "registration_date": "2019-09-01",
        "physical_address": "22 Prospect Road, Walmer, Gqeberha, 6070",
    },
    "2005/444555/07": {
        "company_name": "Frontier Logistics (Pty) Ltd",
        "trading_name": "Frontier Logistics",
        "company_type": "Private Company",
        "status": "Liquidated",
        "registration_date": "2005-04-12",
        "physical_address": "100 Heugh Road, Walmer, Gqeberha, 6070",
    },
    "2011/666777/07": {
        "company_name": "Algoa Bay Trading (Pty) Ltd",
        "trading_name": "Algoa Trading",
        "company_type": "Private Company",
        "status": "Voluntary Liquidation",
        "registration_date": "2011-08-19",
        "physical_address": "5 Marine Drive, Summerstrand, Gqeberha, 6001",
    },
    "2009/888999/23": {
        "company_name": "Kowie Services CC",
        "trading_name": "Kowie Services",
        "company_type": "Close Corporation",
        "status": "Deregistration Final",
        "registration_date": "2009-02-25",
        "physical_address": "3 High Street, Port Alfred, 6170",
    },
    "2016/222333/21": {
        "company_name": "Karoo Digital Holdings (Pty) Ltd",
        "trading_name": "Karoo Digital",
        "company_type": "Private Company (Converted from CC)",
        "status": "Conversion from CC to CO",
        "registration_date": "2016-06-30",
        "physical_address": "12 Church Street, Graaff-Reinet, 6280",
    },
}


def verify_company_registration(registration_number: str) -> dict:
    """
    Verify a company registration number against the CIPC database.
    Returns company details and status.
    """
    if registration_number in MOCK_COMPANIES:
        company = MOCK_COMPANIES[registration_number].copy()
        company["registration_number"] = registration_number
        company["verified"] = True
        company["verification_date"] = datetime.utcnow().isoformat()

        # Determine check status based on all CIPC status values
        if company["status"] == "In Business":
            company["check_status"] = "pass"
        elif company["status"] in (
            "In Liquidation", "Liquidated", "Voluntary Liquidation",
            "Deregistration in Progress", "Deregistration Final",
        ):
            company["check_status"] = "fail"
        elif company["status"] == "Conversion from CC to CO":
            company["check_status"] = "warning"
        else:
            company["check_status"] = "warning"

        return company
    else:
        return {
            "registration_number": registration_number,
            "verified": False,
            "check_status": "fail",
            "company_name": None,
            "status": "Not Found",
            "verification_date": datetime.utcnow().isoformat(),
            "error": "Company registration number not found in CIPC database",
        }


def check_employee_companies(id_number: str) -> list:
    """
    Check if a person (by ID number) has any registered companies.
    Returns a list of companies where the person is a director/member.
    """
    # Mock: certain ID numbers are flagged as having companies
    EMPLOYEE_COMPANIES = {
        "8501015800085": [
            {
                "company_name": "Mzansi Tech Solutions (Pty) Ltd",
                "registration_number": "2015/123456/07",
                "status": "In Business",
                "role": "Director",
                "director_status": "Active",
                "directorship_type": "Active",
                "level": 1,
            }
        ],
        "9002025800086": [
            {
                "company_name": "Phakama Consulting CC",
                "registration_number": "2010/111222/23",
                "status": "In Business",
                "role": "Member",
                "director_status": "Active",
                "directorship_type": "Active",
                "level": 1,
            },
            {
                "company_name": "Ngwenya Holdings CC",
                "registration_number": "2008/777888/23",
                "status": "Deregistration in Progress",
                "role": "Member",
                "director_status": "Resigned",
                "directorship_type": "Active",
                "level": 2,
            },
        ],
        "7803035800087": [],
        "8205045800088": [],
    }

    return EMPLOYEE_COMPANIES.get(id_number, [])
