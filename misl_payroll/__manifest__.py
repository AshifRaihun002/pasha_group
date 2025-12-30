# -*- coding: utf-8 -*-
{
    "name": "MISL Payroll",
    "summary": """
        Manage your payroll (bonus, payslip)""",
    "description": """
        Manage your Payroll
    """,
    "author": "Mir Info Systems Ltd.",
    "website": "https://ergo-ventures.com",
    "category": "Human Resources",
    "version": "18.0.1.0.9",
    # any module necessary for this one to work correctly
    "depends": [
        "hr",
        "hr_contract",
        "hr_payroll",
        "misl_attendance",
        "nm_approval",
        "account",
        "misl_operating_unit",
        "base",
    ],
    # always loaded
    "data": [
        "data/ir_sequence.xml",
        "data/hr_payroll_category.xml",
        "data/salary_rules.xml",
        "data/inherit_hr_payroll_data.xml",
        "data/work_entry_type.xml",
        "data/misl_struct_data_ent.xml",
        "data/other_input_type_data.xml",
        "views/settings.xml",
        "wizard/inherit_hr_payslip_employee.xml",
        "security/group_access_rule.xml",
        "security/ir.model.access.csv",
        "views/approval_config.xml",
        "views/salary_rule_inherit_view.xml",
        "views/inherit_hr_contract.xml",
        "views/inherit_hr_employee.xml",
        "views/mobile_bill_view.xml",
        "views/hr_employee_grade_view.xml",
        "views/inherit_payslip.xml",
        "views/pf_view.xml",
        "views/pf_config_view.xml",
        "views/tax_config_view.xml",
        "views/employee_tax_view.xml",
        "views/bonus_config.xml",
        "views/bonus_batch.xml",
        "views/bonus.xml",
        "views/late_early_deduction_config.xml",
        "views/misl_payroll_menus.xml",
        "wizard/hr_payslip_pay_wizard_view.xml"
    ],
    "installable": True,
    "application": False,
    "auto_install": False,
    "license": "LGPL-3",
}
