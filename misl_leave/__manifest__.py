# -*- coding: utf-8 -*-
{
    "name": "MISL Leave",
    "summary": """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",
    "description": """
        Long description of module's purpose
    """,
    "author": "My Company",
    "website": "http://www.yourcompany.com",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/15.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "18.0.1.0.0",
    # any module necessary for this one to work correctly
    "depends": ["base", "hr_holidays", "misl_employee"],
    # always loaded
    "data": [
        'security/ir.model.access.csv',
        "security/ir_rule.xml",
        "security/hr_admin_group_security.xml",
        
        "data/leave_creation_mail_template.xml",
        "data/leave_approval_mail_template.xml",
        "data/leave_refusal_mail_template.xml",
        "data/leave_delegation_mail_template.xml",
        
        "views/leave_label_change.xml",
        "views/employee_leave_summary.xml",
        "views/hr_leave_type_views.xml",
        "views/inherit_hr_leave.xml",
        
        "report/leave_report_all_template.xml",
        "report/employee_wise_leave_report.xml",

        "wizard/employee_wise_leave_report_wizard.xml",
        "wizard/leave_report_all.xml",
        "wizard/res_config_settings.xml"


        #"views/inherit_hr_employee.xml",
    ],
    # only loaded in demonstration mode
    "demo": [
        "demo/demo.xml",
    ],
    "license": "LGPL-3",
}
