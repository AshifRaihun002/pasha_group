{
    'name': 'Brac Delivery Chalan',
    'version': '17.0.0.2',
    'category': 'Inventory',
    'summary': 'Brac Delivery Chalan Report',
    'depends': ['stock', 'sales_requisition'],
    'data': [
        'security/groups.xml',
        'report/stock_chalan_report.xml',
        'report/stock_chalan_report_template.xml',
        'views/inherit_stock_picking_view_form.xml',
        # 'views/inherit_stock_view_move_line_form.xml'
    ],
    'installable': True,
}
