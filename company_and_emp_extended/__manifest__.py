# -*- coding: utf-8 -*-
{
    "name": "MISL Company",
    "summary": "Create and validate approvals requests",
    "description": """
        Manage your dynamic approval activities
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://www.mirinfosys.com",
    "category": "Human Resources/Approvals",
    "version": "18.0.1.0.0",
    "depends": ["base", "hr_payroll", "misl_employee","misl_operating_unit"],
    # always loaded
    "data": [
        "security/group_access_rule.xml",
        "security/ir.model.access.csv",
        "views/company_extend.xml",
        "views/employee_operating_unite_filter.xml"

    ],
    "application": True,
    "license": "LGPL-3",
}
