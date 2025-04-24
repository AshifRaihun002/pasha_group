# -*- coding: utf-8 -*-
{
    'name': "Money Requisition",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """
Long description of module's purpose
    """,

    'author': "My Company",
    'website': "https://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    'version': '0.1',

    # any module necessary for this one to work correctly
    'depends': ['mail', 'base', 'misl_requisition'],

    # always loaded
    'data': [
        "security/ir.model.access.csv",
        'data/money_requisition_sequences.xml',
        'data/expenses_config.xml',

        'views/money_requisition_views.xml',
        'views/money_requisition_menues.xml',
        'report/print_money_requisition_view.xml',
        'wizard/multi_purchase_to_money_req_wizard_view.xml',
        'wizard/sent_back_money_wizard_view.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    "license": "LGPL-3",
    "application": True
}
