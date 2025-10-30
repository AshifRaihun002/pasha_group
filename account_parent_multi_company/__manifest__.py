{
    'name': "Consolidated Chart of Account Hierarchy",
    'summary': """
        Ability to open consolidated chart of account hierarchical view for multi company""",
    'description': """
This module Adds two Consolidated Chart of account hierarical view.
        * 1. Based on same account code: If account structure is same for every company.
        * 2. Based on account type: If each company is in different country
        * Provide PDF and XLS reports
    
    """,

    'author': 'Mir Info Systems Limited',
    'website': 'http://mirinfosys.com',
    'category': 'Accounting &amp; Finance',
    'version': '18.0.1.0.2',
    'depends': ['account_parent'],
    'data': [
        'views/open_chart_view.xml',
    ],
    'demo': [
    ],
    'qweb': [
    ],
    'installable': True,
    'license': 'LGPL-3',
}