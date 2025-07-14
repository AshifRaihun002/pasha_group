{
    'name': 'LC Management',

    'version': '18.0.5.1',

    'category': 'Purchase',
    'sequence': 1,
    'summary': 'Manage your foreign purchase activities',
    'description': """Manage your foreign purchase activities.""",
    'author': 'Mir InfoSys',
    'depends': ['base', 'purchase', 'mail', 'stock', 'accountant', 'stock_landed_costs', 'stock_accountant', 'misl_requisition'],
    'data': [
        'security/lc_groups.xml',
        'security/ir.model.access.csv',
        'data/lc_sequence.xml',
        'views/menu_items.xml',
        'views/letter_credit_views.xml',
        'views/purchase_order_view.xml',
        'views/account_move_custom.xml',
        'views/landed_cost_template_views.xml',
        'views/stock_landed_cost_view.xml',
    ],
    'application': True,
    'license': 'LGPL-3',
}