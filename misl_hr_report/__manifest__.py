# -*- coding: utf-8 -*-
{
    "name": "MISL Attendance Report",
    "summary": "Generate employee attendance report for HR",
    "description": """
        Manage your attendance hybrid report
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://www.mirinfosys.com",
    "category": "Human Resources/Report",
    "version": "18.0.1.1.0",
    "depends": ["misl_attendance", "ergo_user_application"],
    # always loaded
    "data": [
        # security
        "security/ir.model.access.csv",
        # "security/base_security.xml",
        # data
        # "data/sync_attendance_report_cron.xml",
        # views
        "views/attendance_report_config.xml",
        # "views/attendance_report_view.xml",
        # wizards
        "wizards/misl_hr_reports.xml",
        # reports
        "reports/custom_external_layout.xml",
        "reports/misl_hr_reports.xml",
    ],
    "application": False,
    "license": "LGPL-3",
    "assets": {
        # "web.assets_backend": [
        #     "/misl_hr_report/static/src/js/int_color_widget.js",
        #     "/misl_hr_report/static/src/scss/int_color_widget.scss",
        # ],
        # "web.assets_qweb": [
        #     "/misl_hr_report/static/src/xml/int_color_widget.xml",
        # ],
    },
}
