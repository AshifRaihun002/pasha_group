{
    'name': 'Pasha Production Report',
    'version': '18.0.0.1.6',
    'summary': 'Pasha Production Report',
    'description': """
        Create production report with detailed information of production.
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['base','sale_management', 'mrp', 'so_production_planning', 'pasha_mrp_custom'],
    'data': [
        'security/ir.model.access.csv',

        'reports/daily_production_report.xml',
        'reports/production_planning_print_report.xml',
        'reports/production_planning_report.xml',
        'reports/paperformat.xml',
        'reports/location_inventory_report_action.xml',
        'reports/actual_cost_print_report.xml',

        'views/reports.xml',
        'views/location_inventory_report_template.xml',
        'views/actual_cost_report_template.xml',

        'wizards/planning_report_wizard.xml',
        'wizards/daily_production_report_wizard.xml',
        'wizards/production_planning_print.xml',
        'wizards/location_inventory_wizard.xml',

        'wizards/actual_cost_print_report.xml',
        'views/menu_views.xml',

    ],
    'installable': True,
    'license': 'LGPL-3',
    'auto_install': False,
}