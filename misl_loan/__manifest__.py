# -*- coding: utf-8 -*-
{
    'name': "Employee Loan",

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
    "version": "18.0.1.1.0",

    # any module necessary for this one to work correctly
    'depends': ['base','hr','misl_employee','account', 'misl_payroll', 'nm_approval'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'security/loan_access_rules.xml',
        'data/sequence_number.xml',
        'data/other_input_type_data.xml',
        'data/seq_modification.xml',
        'data/loan_rule.xml',
        'views/approval_config.xml',
        'views/loan.xml',
        'views/loan_configuration.xml',
        'views/loan_modification.xml',
        'views/employee_view_inherit.xml',

    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
}
