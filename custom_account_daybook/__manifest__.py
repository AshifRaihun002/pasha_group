{
    'name': 'Custom Account Daybook',
    'version': '1.0',
    'summary': 'Customizations for Account module',
    'description': """
        This module provides customizations for the Account module.
    """,
    'author': 'Mir Info Systems Limited',
    'website': 'https://mirinfosys.com/',
    'category': 'Accounting',
    'depends': ['account', 'base', 'account_parent'],
    'data': [
        # Add your data files here
        'security/ir.model.access.csv',
        'wizard/group_wise_account_summary_wizard_views.xml',
        'views/account_books_title_views.xml',
        'reports/group_wise_account_summary_tmpl.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
    'license': 'LGPL-3',
}
