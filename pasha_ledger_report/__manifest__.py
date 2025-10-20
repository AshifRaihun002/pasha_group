# -*- coding: utf-8 -*-

{
    "name": "PASHA Partner Ledger Report",
    "summary": "Account Management for PASHA",
    "description": """PASHA Accounting""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.0",
    # any module necessary for this one to work correctly
    "depends": ["base", "account"],
    'external_dependencies': {
        'python': ['xlsxwriter'],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/report_wizard_view.xml',

        'reports/daily_cash_bank_template.xml',

    ],
    "license": "LGPL-3",
}

