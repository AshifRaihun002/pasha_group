# -*- coding: utf-8 -*-
{
    "name": "MISL Employees",
    "summary": """
        MISL Employees""",
    "description": """
        MISL Employees
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://www.ergo-ventures.com/",
    "category": "Employees",
    "version": "18.0.1.1.1",
    # any module necessary for this one to work correctly
    "depends": ["hr", "hr_contract", "nm_approval", "misl_partner","hr_work_entry","base"],
    # always loaded
    "data": [
        "security/access_groups.xml",
        "security/ir.model.access.csv",
        "security/access_rules.xml",
        # "data/approval_type.xml",
        "data/mail_job_permanent.xml",
        "views/emp_skills_view.xml",
        "views/emp_skills_menu.xml",
        "views/emp_clearance_seq.xml",
        "views/emp_clearance_view.xml",
        "views/inherit_hr_contract.xml",
        "views/inherit_resource_calendar.xml",
        "views/contract_modification_view.xml",
        "views/hr_contract_cron_actions.xml",
        "views/hr_employee.xml",
        "views/approval_config_view.xml",
        "views/work_section.xml",
        'wizard/employee_report_wizard_view.xml',
        'report/employee_report.xml',
        'data/employee_id_sequence.xml',
        'data/leave_manager_cron.xml'
    ],

    "license": "LGPL-3",
}
