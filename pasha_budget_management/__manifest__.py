{
    'name': 'Budget Management',
    'version': '18.0.0.8',
    'summary': 'Manage Budget & Costing',
    'description': """
        Manage Budget & Calculate Costing
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Accounting',
    'depends': [
        'sale_management',
        'sale_project',
        'sale',
        'mrp',
        'account_budget',
        'project',
        'analytic',
        'purchase',
        'nm_approval'
    ],
    'data': [
        'data/sequence.xml',
        'security/budget_security.xml',
        'security/ir.model.access.csv',
        'report/budget_cost_report.xml',
        'views/budget_report.xml',
        'views/budget_views.xml',
        'views/sale_order_view_inherit.xml',
        'wizard/sent_back_budget_wizard_view.xml',
        'wizard/budget_creation_wizard.xml',
        'views/menu.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}