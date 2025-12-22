# -*- coding: utf-8 -*-
{
    "name": "MIR Food Bill Deduction",
    "summary": """
            MIR Food Bill Deduction .......""",
    "description": """
        MIR Food Deduction......................................
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://ergo-ventures.com",
    "category": "Hr",
    "version": "18.0.1.1.0",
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
        'data/food_bill_sequence.xml',
        'views/misl_food_bill_deduction.xml',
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