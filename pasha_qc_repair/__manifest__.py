# -*- coding: utf-8 -*-
{
    'name': "Pasha Qc Repair",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """ For Pasha Quality Check and Product/Service Repair Purposes. """,

    'author': "MISL Team",
    'website': "https://mirinfosys.com/",

    'category': 'ERP',
    'version': '18.0.2.1.1',

    # any module necessary for this one to work correctly
    'depends': ['base', 'quality_repair', 'quality_control', 'stock', 'pasha_private_sale'],

    # always loaded
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/inherited_quality_check_views.xml',
        'views/templates.xml',
        'views/inherited_stock_scrap_view.xml',
        'views/inherited_repair_order_view.xml',
        'views/inherited_stock_picking.xml',
        'views/inherited_stock_move_view.xml',
        'views/post_landing_inspection_view.xml',
        'wizard/qc_scrap_wizard_view.xml',
        'wizard/qc_repair_wizard_view.xml',
    ],
    # only loaded in demonstration mode
    'license': 'LGPL-3',
}
