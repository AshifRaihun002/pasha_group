# -*- coding: utf-8 -*-
{
    "name": "Attendance Management",
    "summary": "Generate employee attendance report",
    "description": """
        Manage employee's attendances and generate report for hr report,
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://www.mirinfosys.com",
    "category": "Human Resources",
    "version": "18.0.1.1.5",
    # any module necessary for this one to work correctly
    "depends": ["hr", "hr_attendance", "misl_employee", "base_geolocalize"],
    # always loaded
    "data": [
        "security/ir.model.access.csv",
        "security/misl_attendance_rules.xml",

        "data/misl_attendance_cron.xml",

        "views/misl_attendance_menus.xml",
        "views/device_config.xml",
        "views/attendance_data.xml",
        "views/misl_attendance_views.xml",
        "views/misl_attendance_shift_views.xml",

        "wizards/attendance_sync_wizard.xml",
    ],
    "license": "LGPL-3",
    # only loaded in demonstration mode
}
