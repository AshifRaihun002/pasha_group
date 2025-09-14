# Manifest file of warehouse_access_control
{
    'name': 'Warehouse Access Management',
    'version': '18.0.1.1',
    'depends': ['base', 'stock'],

    'description': '''
       Warehouse Access Control
   ''',
    'author': "MISL Team",
    'website': "https://mirinfosys.com/",

    'data': [
        'views/res_users_views.xml',
        'security/warehouse_group.xml',
        'security/warehouse_security.xml',
    ],
    "license": "LGPL-3",
    'images': ['static/description/banner.png'],
    'category': 'Warehouse',
    'installable': True,
    'application': False,
}
