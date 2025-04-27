{
    'name': 'SO Production Planning',
    'version': '18.0.0.0',
    'summary': 'Single Sales Order Production Planning',
    'description': """
        Create production plans from individual sales orders with detailed planning lines
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['base', 'sale_management', 'mrp'],
    'data': [
        'security/so_production_planning_groups.xml',
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'views/so_production_planning_views.xml',
        'views/mrp_production_views.xml',
        'reports/production_planning_report.xml',
        'views/reports.xml',
        'wizards/planning_report_wizard.xml',
        'views/menu_views.xml',

    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}