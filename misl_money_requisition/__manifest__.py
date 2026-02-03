{
    'name': "Money Requisition",

    'summary': "This module is used for Money Requisitions and approval purposes",

    'description': """
    With the help of this module for specific purchases the money requisition to the proper authority can be done. 
    """,

    'author': "Mir Info Systems Ltd Team",
    'website': "https://mirinfosys.com/",

    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    'category': 'Accounting/Accounting',
    'version': '18.0.2.2.5',

    # any module necessary for this one to work correctly
    'depends': ['base', 'misl_requisition', 'account', 'misl_rfq', 'project', 'hr_expense', 'pasha_accounting'],
    # always loaded
    'data': [
        'security/money_requisition_security.xml',
        'security/money_req_security_record_rule.xml',
        "security/ir.model.access.csv",
        'data/money_requisition_sequences.xml',
        'data/expenses_config.xml',
        'data/requisition_store_action.xml',
        'data/custom_expense_sequence.xml',
        'views/res_config_setting_view.xml',
        'views/res_company_views.xml',
        'views/money_requisition_views.xml',
        'views/money_requisition_menues.xml',
        'views/inherited_stock_picking_view.xml',
        'views/inherited_account_move_view.xml',
        'views/inherited_account_payment_register_view.xml',
        'views/inherited_account_journal_view.xml',
        'views/inherited_requisition_master_view.xml',
        'views/vendor_pay_menu_rename_view.xml',
        'views/expense_sequence_view.xml',
        'report/print_money_requisition_view.xml',
        'wizard/multi_purchase_to_money_req_wizard_view.xml',
        'wizard/sent_back_money_wizard_view.xml',
        'wizard/payment_return_jounal_wizard_view.xml',
        'wizard/inherit_acc_pay_reversal_inherit.xml',
    ],
    # only loaded in demonstration mode
    'demo': [
        'demo/demo.xml',
    ],
    "license": "LGPL-3",
    "application": True
}
