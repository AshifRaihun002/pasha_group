# -*- coding: utf-8 -*-
{
    'name': "Sales Delivery Report",

    'summary': "Several Sale Order Delivery Reports for products",

    'description': """
Long description of module's purpose
    """,

    'author': "Mazharul Islam Bhuiyan",
    'website': "https://mirinfosys.com/",
    'category': 'ERP-Sales',
    'version': '18.0.2.1.1',
    'depends': ['base', 'project', 'pasha_qc_repair', 'report_xlsx', 'stock', 'uom', 'sale_management', 'mail', 'product'],

    # always loaded
    'data': [
        'security/product_category_security.xml',
        'security/product_management_security.xml',
        'security/product_uom_security.xml',
        'security/internal_transfer_security.xml',
        'security/stock_wh_location_security.xml',
        'security/internal_transfer_rec_rule.xml',

        'security/ir.model.access.csv',
        'data/mail_template.xml',

        'views/sales_delivery_menu.xml',
        'views/delivery_report_year_views.xml',
        'views/inherit_stock_picking_mail_view.xml',
        'views/product_management_views.xml',
        # 'views/product_category_manage_view.xml',
        # 'views/product_uom_security_views.xml',
        'views/stock_pick_valid_security_view.xml',
        # 'views/internal_transfer_security_view.xml',
        'wizard/customer_ppl_delivery_wizard_views.xml',
        'wizard/ld_calculation_wizard_views.xml',
        'wizard/sales_collection_report_wizard_views.xml',
        'report/custom_so_delivery_report.xml',
        'report/ld_project_xlsx_view_report.xml',
        'report/customer_ppl_delivery_report.xml',
        'report/sales_collection_excel_report.xml',
    ],

    'demo': [
        'demo/demo.xml',
    ],
    'sequence': -99,
    "license": "LGPL-3",
    'application': True,
    'installable': True,
}
