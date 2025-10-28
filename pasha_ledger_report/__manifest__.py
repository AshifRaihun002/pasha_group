# -*- coding: utf-8 -*-

{
    "name": "PASHA Partner Ledger Report",
    "summary": "Account Management for PASHA",
    "description": """PASHA Accounting""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.1",
    # any module necessary for this one to work correctly
    "depends": ["base", "account","stock"],
    'external_dependencies': {
        'python': ['xlsxwriter'],
    },
    'data': [
        'security/ir.model.access.csv',
        'data/ir_sequence_data.xml',
        'views/report_wizard_view.xml',
        'views/inherited_product_template_views.xml',
        'reports/daily_cash_bank_template.xml',

    ],
    "license": "LGPL-3",
}

