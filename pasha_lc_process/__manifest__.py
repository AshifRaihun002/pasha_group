{
    'name': 'LC Management',

    'version': '18.0.4.8',

    'category': 'Purchase',
    'sequence': 1,
    'summary': 'Manage your foreign purchase activities',
    'description': """Manage your foreign purchase activities.""",
    'author': 'Mir InfoSys',
    'depends': ['base', 'purchase', 'mail', 'stock', 'account', 'stock_landed_costs',],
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
        # 'views/requisition_master_view.xml',
        # 'views/res_user_custom_view.xml',
        # 'views/employee_loan_management_line_views.xml',

    ],
    'application': True,
    'license': 'LGPL-3',
}