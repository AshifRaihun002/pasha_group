# -*- coding: utf-8 -*-
{
    "name": "PASHA Tender",
    "summary": "PASHA Tender.",
    "description": """PASHA Tender.""",
    "author": "Mehedi Khan",
    "website": "https://www.misl.com",
    # for the full list
    "category": "report",
    "version": "18.0.1.0.0",
    # any module necessary for this one to work correctly
    "depends": ["base", "product"],
    # always loaded
    "data": [
        "security/ir.model.access.csv",

        "views/tender_floating_view.xml",
        "views/tender_purchase_view.xml",
        "views/tender_selection_view.xml",
    ],
    "license": "LGPL-3",
}
