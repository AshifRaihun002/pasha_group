{
    'name': 'Multi-SO Production Planning',
    'version': '18.0.0.2',
    'summary': 'Plan production across multiple sales orders',
    'description': """
        This module allows production planning across multiple sales orders,
        optimizing manufacturing schedules and resource allocation.
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['sale', 'mrp', 'sale_mrp', 'product'],
    'data': [
        # 'security/production_planning_groups.xml',
        'security/ir.model.access.csv',
        'views/production_planning_views.xml',
        'views/menu_views.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}