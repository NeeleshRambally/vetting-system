"""
Mock Director Verification Service.
Simulates 3-level deep directorship lookups for company structures.
"""

from datetime import datetime


# Mock directorship data: company registration -> list of directors at different levels
MOCK_DIRECTORS = {
    "2015/123456/07": [
        {
            "full_name": "Sipho Nkosi",
            "id_number": "8501015800085",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
        {
            "full_name": "Thandi Moyo",
            "id_number": "8702025800090",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
        {
            "full_name": "James van der Merwe",
            "id_number": "7905035800091",
            "director_status": "Active",
            "directorship_type": "Alternating",
            "role": "Director",
            "level": 2,
        },
    ],
    "2018/654321/07": [
        {
            "full_name": "Nomsa Dlamini",
            "id_number": "8203015800092",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
        {
            "full_name": "Bongani Zulu",
            "id_number": "7801025800093",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
    ],
    "2010/111222/23": [
        {
            "full_name": "Mandla Khumalo",
            "id_number": "9002025800086",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Member",
            "level": 1,
        },
        {
            "full_name": "Zanele Mthembu",
            "id_number": "8504035800094",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Member",
            "level": 1,
        },
        {
            "full_name": "David Botha",
            "id_number": "7006045800095",
            "director_status": "Resigned",
            "directorship_type": "Active",
            "role": "Member",
            "level": 2,
        },
    ],
    "2012/333444/07": [
        {
            "full_name": "Peter Joubert",
            "id_number": "7508055800096",
            "director_status": "Suspended",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
    ],
    "2020/555666/07": [
        {
            "full_name": "Lindiwe Ngcobo",
            "id_number": "8809065800097",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
        {
            "full_name": "Themba Sithole",
            "id_number": "8101075800098",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
        {
            "full_name": "Sarah Johnson",
            "id_number": "8503085800099",
            "director_status": "Active",
            "directorship_type": "Alternating",
            "role": "Director",
            "level": 2,
        },
        {
            "full_name": "Ahmed Patel",
            "id_number": "7704095800100",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Trustee Member",
            "level": 3,
        },
    ],
    "2008/777888/23": [
        {
            "full_name": "Mandla Khumalo",
            "id_number": "9002025800086",
            "director_status": "Resigned",
            "directorship_type": "Active",
            "role": "Member",
            "level": 1,
        },
    ],
    "2019/999000/07": [
        {
            "full_name": "Ayanda Mkhize",
            "id_number": "8606105800101",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
        {
            "full_name": "Fatima Hassan",
            "id_number": "8908115800102",
            "director_status": "Active",
            "directorship_type": "Active",
            "role": "Director",
            "level": 1,
        },
    ],
}


def get_directors(registration_number: str) -> dict:
    """
    Get all directors for a company at 3 levels of company structure.
    """
    directors = MOCK_DIRECTORS.get(registration_number, [])

    levels = {1: [], 2: [], 3: []}
    for d in directors:
        level = d.get("level", 1)
        if level in levels:
            levels[level].append(d)

    total_directors = len(directors)
    active_count = sum(1 for d in directors if d["director_status"] == "Active")
    resigned_count = sum(1 for d in directors if d["director_status"] == "Resigned")
    suspended_count = sum(1 for d in directors if d["director_status"] == "Suspended")

    check_status = "pass"
    if suspended_count > 0:
        check_status = "warning"
    if not directors:
        check_status = "warning"

    return {
        "registration_number": registration_number,
        "directors": directors,
        "levels": levels,
        "total_directors": total_directors,
        "active_count": active_count,
        "resigned_count": resigned_count,
        "suspended_count": suspended_count,
        "check_status": check_status,
        "verification_date": datetime.utcnow().isoformat(),
    }
