# -*- coding: utf-8 -*-

{
    "name": "PASHA Advance Payment",
    "summary": "Advance Payment Management for PASHA",
    "description": """PASHA Advance Payment""",
    "author": "MISL",
    "website": "https://www.mirinfosys.com",
    "version": "18.0.0.1",
    # any module necessary for this one to work correctly
    "depends": ["base", "mail", "purchase", "misl_rfq", "pasha_invoice_payment"],
    # always loaded
    "data": [
        'views/purchase_order_views.xml'
    ],
    "license": "LGPL-3",
}

