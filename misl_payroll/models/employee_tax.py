from odoo import fields, models


class EmployeeTax(models.Model):
    _name = "misl.tax"
    _order = "id desc"
    _description = "This model is used to keep track of employees' TAX."
    _rec_name = "name"

    name = fields.Char(
        string="Name",
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("misl.tax"),
    )

    employee_id = fields.Many2one("hr.employee", string="Employee Name")
    contract_id = fields.Many2one(
        "hr.contract",
        string="Contract",
        required=True,
        help="The contract for which applied this input",
        related="employee_id.contract_id",
    )
    tax_config_id = fields.Many2one("tax.config", string="Tax Rule")
    payslip_line_id = fields.Many2one("hr.payslip.line", string="Payslip Line")

    month = fields.Char(string="Month")
    year = fields.Char(string="Year")
    date_start = fields.Date(string="From Date")
    date_end = fields.Date(string="To Date")
    amount = fields.Float(string="Tax Amount")


class InheritHrEmployee(models.Model):
    _inherit = "hr.employee"

    tds_amount = fields.Float(string="TDS Amount")
