# -*- coding: utf-8 -*-
{
    'name': "hr_meal_management",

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
    'depends': ['base','hr','stock','stock_account'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/location_data.xml',
        'views/views.xml',
        'views/food_consumption_info_view.xml',
        'views/templates.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],

"license": "LGPL-3",
}

