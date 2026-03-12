"""
Mock Property Transfer Verification Service.
Checks if any property has been transferred to an employee.
"""

from datetime import datetime

# Mock property transfer records by ID number
PROPERTY_TRANSFERS = {
    "9002025800086": [
        {
            "property_description": "Erf 1234, Walmer, Gqeberha",
            "property_address": "15 Marine Drive, Walmer, Gqeberha, 6070",
            "transfer_date": "2023-06-15",
            "title_deed_number": "T12345/2023",
            "property_type": "Residential",
            "estimated_value": "R 2,800,000.00",
        },
        {
            "property_description": "Erf 5678, Summerstrand, Gqeberha",
            "property_address": "88 Beach Road, Summerstrand, Gqeberha, 6001",
            "transfer_date": "2024-01-20",
            "title_deed_number": "T67890/2024",
            "property_type": "Residential",
            "estimated_value": "R 4,500,000.00",
        },
    ],
    "8501015800085": [
        {
            "property_description": "Erf 9012, Lorraine, Gqeberha",
            "property_address": "22 Circular Drive, Lorraine, Gqeberha, 6025",
            "transfer_date": "2022-03-10",
            "title_deed_number": "T11111/2022",
            "property_type": "Residential",
            "estimated_value": "R 3,200,000.00",
        },
    ],
}


def check_property_transfers(id_number: str) -> dict:
    """
    Check if any property has been transferred to a person.
    """
    transfers = PROPERTY_TRANSFERS.get(id_number, [])

    return {
        "id_number": id_number,
        "properties": transfers,
        "total_properties": len(transfers),
        "check_status": "warning" if transfers else "pass",
        "verification_date": datetime.utcnow().isoformat(),
    }
