{
    'name': 'Pasha Sale Cost Plus',
    'version': '18.0.0.0.1',
    'summary': 'Manage sale cost price for Pasha Group.',
    'description': 'This module allows to manage cost price for Pasha Group.',
    'category': 'Sales',
    'author': 'Mir Info Systems Ltd.',
    'website': 'https://mirinfosys.com/',
    'license': 'LGPL-3',
    'depends': [
        'sale',
        'pasha_private_sale',
        'pasha_mrp_custom',
    ],
    'data': [
        'views/product_cost_plus_view.xml',
        'views/sale_order_line_inherit_view.xml',
        'views/product_template_inherit.xml',
    ],


    'licenses': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': True
}
