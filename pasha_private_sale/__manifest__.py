{
    'name': 'Pasha Private Sale',
    'version': '18.0.1.7.7',
    'summary': 'Manage private sales for Pasha Group.',
    'description': 'This module allows the Pasha Group to manage private sales, including customer-specific offers and discounts.',
    'category': 'Sales',
    'author': 'Mir Info Systems Ltd.',
    'website': 'https://mirinfosys.com/',
    'license': 'LGPL-3',
    'depends': [
        'sale_project',
        'sale_crm',
        'contacts',
        'project',
        'misl_partner',
        'repair',
        'stock',
        'sale_management',
        'sale',
        'mrp'
    ],
    'data': [
        'security/ir.model.access.csv',
        'security/private_sale_security.xml',
        'views/crm_pipeline_view_inherit.xml',
        'views/crm_stage_view_inherit.xml',
        'views/sale_order_view_inherit.xml',
        'views/sales_stage_views.xml',
        'views/sales_stage_history_views.xml',
        'views/res_users_view_inherit.xml',
        'views/product_template_inherit_view.xml',
        'views/product_cost_plus_view.xml',
        'views/inherited_stock_picking_delivery_view.xml',
        'views/sale_order_line_inherit_view.xml',
        'views/sale_order_line_specification_wizard_view.xml',
        'views/inherited_repair_order_view.xml',
        'wizard/mail_compose_message_offer_view.xml',
        'data/sales_stage_data.xml',
        'data/mail_template_layout_custom.xml',
        'report/report_custom_quotation.xml',
    ],

    'demo': [

    ],
    'assets': {
        'web.report_assets_common': [
            'pasha_private_sale/static/src/scss/report_styles.scss',
        ],
    },
    'licenses': 'LGPL-3',
    'installable': True,
    'auto_install': False,
    'application': True
}
