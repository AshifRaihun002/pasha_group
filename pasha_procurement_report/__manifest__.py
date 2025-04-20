# -*- coding: utf-8 -*-
{
    'name': "PASA Purchase Requisition Report",

    'summary': "Short (1 phrase/line) summary of the module's purpose",

    'description': """PASA Purchase Requisition Report.
    """,
    'author': "Mehedi Khan",
    'website': "https://www.misl.com",

    # for the full list
    'category': 'report',
    'version': '18.0.1.0.1',

    # any module necessary for this one to work correctly
    'depends': ['misl_rfq'],

    # always loaded
    'data': [
        'report/common_pasha_external_layout_standard.xml',
        'report/common_pasha_report_paperformats.xml',

        'report/purchase_order_requisition_report_actions.xml',
        'report/purchase_order_requisition_report_templates.xml',

        'report/purchase_order_format_report_actions.xml',
        'report/purchase_order_format_report_templates.xml',

        'report/comparative_statement_report_actions.xml',
        'report/comparative_statement_report_templates.xml',

        'report/grn_report_action.xml',
        'report/grn_report_template.xml',

        'views/res_company.xml',
    ],

    'license': 'LGPL-3',
}

