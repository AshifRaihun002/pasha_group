{
    'name': 'Pasha MRP Custom',
    'version': '18.0.1.4.7',
    'summary': 'Manufacturing Customization',
    'description': """
        Manufacturing customization
    """,
    'author': 'Md Raihan Alam',
    'website': 'https://mirinfosys.com',
    'category': 'Manufacturing',
    'depends': ['base', 'mrp', 'sale_management', 'sale', 'so_production_planning', 'stock', 'repair', 'misl_requisition', 'pasha_helpdesk_repair', 'pasha_budget_management', 'project'],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',
        'data/project_stage_lost.xml',
        'wizards/sale_order_create_project_wizard_views.xml',
        'wizards/repair_product_selection_wizard_views.xml',
        'views/mrp_production_views.xml',
        'views/sale_order_view_inherit.xml',
        'views/stock_scrap_inherit.xml',
        'views/inherited_store_requisition_view.xml',
        'views/repair_order_inherit.xml',
        'views/product_template_inherit.xml',
        'views/inherited_stock_picking_view.xml',
        'wizards/mrp_scrap_wizard.xml',
        'views/product_cost_plus_view.xml',

        'views/bom_overview_inherit_view.xml',
        # 'views/bom_cost_overview_inherit.xml',
    ],
    'assets': {
        'web.assets_backend': [
            # 'pasha_mrp_custom/static/src/js/bom_overview_patch.js',
            'pasha_mrp_custom/static/src/xml/bom_overview_template.xml',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
    'auto_install': False,
}