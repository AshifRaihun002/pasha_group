# -*- coding: utf-8 -*-
{
    "name": "Portal User Leave Management",
    "summary": "Portal User Leave",
    "description": """
        Manage employee's attendances and generate report for hr report,
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://www.mirinfosys.com",
    "category": "Human Resources",
    "version": "18.0.1.0.1",

    'depends': ['web', 'hr_holidays', 'portal', 'misl_attendance', 'misl_movement', 'hr_payroll'],
    'data': [
        'security/hr_leave_security.xml',
        'security/ir.model.access.csv',
        'views/portal_leave_view.xml',
        'views/portal_leave_form.xml',

        'views/portal_attendance_form.xml',

        'views/portal_attendance_view.xml',
        'views/payslip_dashboard_icon_view.xml',
        'views/leave_dashboard_views.xml',
        'views/employee_portal_view_from.xml',
        'views/employee_profile_portal.xml',
        # 'views/portal_user_menu_hide.xml',
        # 'views/portal_attendance_form.xml',
    ],
    "license": "LGPL-3",
    'installable': True,
    'application': True,
    'assets': {
        'web.assets_frontend': [
            'leave_portal_management/static/src/payslip_records_printer.css',
            'leave_portal_management/static/src/js/sale_portal_menu_hide.js',

            # 'leave_portal_management/static/src/js/leave_pie_chart.js',
            # 'leave_portal_management/static/src/js/leave_pie_chart_entry.js',

            # 'https://cdn.jsdelivr.net/npm/chart.js',
            # 'leave_portal_management/static/src/xml/leave_pie_chart.xml',
        ],
        'web.assets_backend': [
             'leave_portal_management/static/src/css/leave_dashboard.css',
            'leave_portal_management/static/src/js/leave_dashboard.js',
            'leave_portal_management/static/src/xml/leave_pie_chart.xml',
        ],
    },


}
