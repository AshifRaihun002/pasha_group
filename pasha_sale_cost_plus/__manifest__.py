{
    'name': 'Pasha Sale Cost Plus',
    'version': '18.0.0.0.0',
    'summary': 'Manage sale cost price for Pasha Group.',
    'description': 'This module allows to manage cost price for Pasha Group.',
    'category': 'Sales',
    'author': 'Mir Info Systems Ltd.',
    'website': 'https://mirinfosys.com/',
    'license': 'LGPL-3',
    'depends': [
        'pasha_private_sale',
        'pasha_mrp_custom',
    ],
    'data': [
        'views/product_cost_plus_view.xml',
    ],


    'licenses': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': True
}
