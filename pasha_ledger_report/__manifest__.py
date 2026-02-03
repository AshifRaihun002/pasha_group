# -*- coding: utf-8 -*-

{
    "name": "PASHA Partner Ledger Report",
    "summary": "Account Management for PASHA",
    "description": """PASHA Accounting""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.1.4",
    # any module necessary for this one to work correctly
    "depends": ["base", "account","stock", "pasha_accounting"],
    'external_dependencies': {
        'python': ['xlsxwriter'],
    },
    'data': [
        'security/ir.model.access.csv',
        'views/report_wizard_view.xml',
        'views/inherited_product_template_views.xml',
        'views/inherited_product_category_view.xml',
        'views/account_move_views.xml',
        'reports/daily_cash_bank_template.xml',
        'reports/custom_invoice_report.xml',

    ],
    "license": "LGPL-3",
}

