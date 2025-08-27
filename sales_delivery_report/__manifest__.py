# -*- coding: utf-8 -*-
{
    'name': "Sales Delivery Report",

    'summary': "Several Sale Order Delivery Reports for products",

    'description': """
Long description of module's purpose
    """,

    'author': "Mazharul Islam Bhuiyan",
    'website': "https://mirinfosys.com/",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'ERP-Sales',
    'version': '18.0.1.0.4',

    # any module necessary for this one to work correctly
    'depends': ['base', 'project', 'pasha_qc_repair', 'report_xlsx', 'stock', 'sale_management', 'mail'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/mail_template.xml',

        'views/sales_delivery_menu.xml',
        'views/delivery_report_year_views.xml',
        'views/inherit_stock_picking_mail_view.xml',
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
