{
    'name': 'Invoice Payment',
    'version': '18.0.0.0',
    'summary': 'Invoice Payment',
    'description': """
        Create Invoice wise Payment from Accounting module
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Accounting',
    'depends': ['base', 'accountant', 'sale', 'purchase'],
    'data': [
        'views/inherit_account_payment_view.xml'

    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}