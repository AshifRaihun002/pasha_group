# -*- coding: utf-8 -*-
{
    'name': "MISL Overtime",

    'summary': """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",

    'description': """
        Long description of module's purpose
    """,

    'author': "My Company",
    'website': "http://www.yourcompany.com",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Uncategorized',
    "version": "18.0.1.0.2",

    # any module necessary for this one to work correctly
    'depends': ['base','hr','misl_attendance'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'data/overtime_seq.xml',
        # 'views/menu.xml',
        'views/overtime.xml',
        'views/overtime_approve_attendance.xml',

    ],
    "license": "LGPL-3",

    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
