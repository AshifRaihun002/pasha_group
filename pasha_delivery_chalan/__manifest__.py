{
    'name': 'Pasha Delivery Chalan',
    'version': '18.0.1.0',
    'category': 'Inventory',
    'summary': 'Pasha Delivery Chalan Report',
    'author': 'Mazharul Islam Bhuiyan',
    'depends': ['stock'],
    'data': [
        'report/stock_chalan_report.xml',
        'report/stock_chalan_report_template.xml',
        'views/inherit_stock_picking_view_form.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}
