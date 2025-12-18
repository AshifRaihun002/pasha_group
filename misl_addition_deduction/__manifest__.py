# -*- coding: utf-8 -*-
{
    "name": "MIR Akhter Addition Deduction",
    "summary": """
            MIR Addition Deduction .......""",
    "description": """
        MIR Addition Deduction......................................
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://ergo-ventures.com",
    "category": "Hr",
    "version": "18.0.1.0.0",
    # any module necessary for this one to work correctly
    "depends": [
        "hr",
        "hr_contract",
        "hr_payroll",
        "misl_attendance",
        "account",
        "misl_payroll"],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        'views/misl_deduction_addition.xml',
    ],
    "assets": {
        "web.assets_backend": [

        ],
        "web.assets_qweb": [

        ],
    },
    "installable": True,
    "application": False,
    "auto_install": True,
}