# -*- coding: utf-8 -*-

{
    "name": "PASHA Advance Payment",
    "summary": "Advance Payment Management for PASHA",
    "description": """PASHA Advance Payment""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.4",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "purchase", "misl_rfq", "pasha_invoice_payment", "nm_approval"],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        'views/purchase_order_views.xml',
        'views/account_move_view.xml',
        'views/account_payment_form.xml',
        'wizard/sent_back_wizard_view.xml'
    ],
    "license": "LGPL-3",
}

