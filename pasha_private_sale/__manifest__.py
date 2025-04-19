{
    'name': 'Pasha Private Sale',
    'version': '18.0.0.0.1',
    'summary': 'Manage private sales for Pasha Group.',
    'description': 'This module allows the Pasha Group to manage private sales, including customer-specific offers and discounts.',
    'category': 'Sales',
    'author': 'Mir Info Systems Ltd.',
    'website': 'https://mirinfosys.com/',
    'license': 'LGPL-3',
    'depends': [
        'sale',
        'crm',
        'contacts'
    ],
    'data': [
        'views/inherit_crm_pipeline_view.xml',
        # 'security/ir.model.access.csv',
    ],

    'demo': [

    ],
    'installable': True,
    'auto_install': False,
    'application': True
}
