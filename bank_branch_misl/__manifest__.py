# -*- coding: utf-8 -*-
{
    "name": "MIR Bank Branch",
    "summary": """
            MIR Bank Branch .......""",
    "description": """
        MIR Branch bank......................................
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://ergo-ventures.com",
    "category": "Hr",
    "version": "18.0.1.0.0",
    # any module necessary for this one to work correctly
    "depends": [
        "hr",
        "hr_contract",
        "contacts",
        ],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        'views/bank_branch.xml',
    ],

    "installable": True,
    "application": False,
    "auto_install": True,
}