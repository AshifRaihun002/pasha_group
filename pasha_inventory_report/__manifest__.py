# -*- coding: utf-8 -*-
{
    'name': "Inventory Report",
    'summary': "Short (1 phrase/line) summary of the module's purpose",
    'description': """ Stock Report """,
    'author': "MISL",
    'website': "https://www.mirinfosys.com",
    'category': 'Uncategorized',
    'version': '18.1',
    'depends': ['base', 'stock', 'sale_stock'],
    'data': [
        'security/ir.model.access.csv',
        'wizard/inventory_custom_report_wizard.xml',
        'views/menus.xml',
        'reports/inventory_custom_report.xml',

    ],
    'license': 'LGPL-3',
    'installable': True,
    'application': False,
    'auto_install': False,
}
