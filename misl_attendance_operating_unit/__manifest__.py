# -*- coding: utf-8 -*-
{
    "name": "MISL Attendance Operating Unit",
    "summary": """
        Enabled operating unit for attendances.
        """,
    "description": """
        This module enabled operating unit for attendances.
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://www.mirinfosys.com",
    "category": "Human Resources",
    "version": "18.0.0.1",
    # any module necessary for this one to work correctly
    "depends": ["misl_attendance", "misl_operating_unit", "misl_hr_report", "misl_employee"],
    # always loaded
    "data": [
        "security/record_rules.xml",
        "views/misl_attendance_views.xml",
        "views/misl_attendance_shift_views.xml",
        "wizards/misl_hr_reports.xml",
    ],
    "license": "LGPL-3",
}
