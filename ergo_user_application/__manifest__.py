# -*- coding: utf-8 -*-
{
    "name": "User Applications",
    "summary": """
    Employee applicatrions for:
    -- Leave Application
    -- Shift Exchange Application
    -- Movement Application
    -- Employee Profile""",
    "description": """
        Employee applicatrions for:
    -- Leave Application
    -- Shift Exchange Application
    -- Movement Application
    -- Employee Profile
    """,
    "category": "Human Resource",
    "author": "MISL",
    "company": "Mir Info Systems Ltd.",
    "maintainer": "Mir Info Systems Ltd.",
    "website": "https://www.mirinfosys.com",
    "version": "0.1",
    # any module necessary for this one to work correctly
    "depends": ["hr", "hr_holidays", "misl_attendance", "misl_movement", "misl_leave"],
    # always loaded
    "data": [
        # 'security/ir.model.access.csv',
        "data/app_sequence_cron.xml",
        "data/misl_attendance_cron.xml",
        "views/ergo_user_application_menus.xml",
        "views/misl_attendance.xml",
        "views/leave_application.xml",
        "views/movement_application.xml",
        # "views/shift_exchange_request.xml",
    ],
"license": "LGPL-3",
}
