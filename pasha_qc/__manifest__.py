# -*- coding: utf-8 -*-
{
    "name": "PASHA Quality Control",
    "summary": "PASHA Quality Control.",
    "description": """PASHA Quality Control.
    """,
    "author": "Mehedi Khan",
    "website": "https://www.misl.com",
    # for the full list
    "category": "report",
    "version": "18.0.1.0.5",
    # any module necessary for this one to work correctly
    "depends": ["base", "purchase", "stock", "nm_approval", "quality_control"],
    # always loaded
    "data": [
        "security/ir.model.access.csv",
        "views/res_stock_picking_view.xml",
        "wizard/stock_picking_qc_wizard_view.xml",
    ],
    "license": "LGPL-3",
}
