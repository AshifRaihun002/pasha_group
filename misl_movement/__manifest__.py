# -*- coding: utf-8 -*-
{
    "name": "Movement",
    "summary": """
        Short (1 phrase/line) summary of the module's purpose, used as
        subtitle on modules listing or apps.openerp.com""",
    "description": """
        Long description of module's purpose
    """,
    "author": "MISL",
    "website": "http://www.yourcompany.com",
    # Categories can be used to filter modules in modules listing
    # Check https://github.com/odoo/odoo/blob/12.0/odoo/addons/base/data/ir_module_category_data.xml
    # for the full list
    "category": "Uncategorized",
    "version": "18.0.1.0.0",
    "application": True,
    # any module necessary for this one to work correctly
    "depends": ["base", "hr", "misl_employee", "hr_attendance", "misl_attendance", ],
    # always loaded
    "data": [
        "security/movement_approval_security.xml",
        "security/ir.model.access.csv",
        # "data/approval_type.xml",
        "data/movement_creation_mail_template.xml",
        "data/movement_approval_mail_template.xml",

        "views/approval_config.xml",
        "views/movement_view.xml",
        "views/movement_sequences.xml",
    ],
    "license": "LGPL-3",
}
