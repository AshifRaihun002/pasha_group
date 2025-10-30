# -*- coding: utf-8 -*-

{
    "name": "PASHA Accounting",
    "summary": "Account Management for PASHA",
    "description": """PASHA Accounting""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.1.3",
    # any module necessary for this one to work correctly
    "depends": ["base", "account", "nm_approval", "pasha_po_invoice", "accountant", "stock", "product", "account_asset", "account_reports"],
    # always loaded
    "data": [
        'security/account_security.xml',
        # 'security/ir.model.access.csv',
        'views/account_move_form.xml',
        'views/account_move_list_dashboard_views.xml',
        'views/account_asset_views.xml',
        'views/product_category_view.xml',
        'views/journal_report_extension.xml',
        # 'wizard/sent_back_wizard_view.xml'
    ],
    "license": "LGPL-3",
}

