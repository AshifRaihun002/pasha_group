from datetime import datetime, time, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
import calendar

class EmployeeBonus(models.Model):
    _name = "misl.bonus"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "employee_id"


    name = fields.Char(string="Name", readonly=True, default=lambda self: "Bonus/")
    employee_id = fields.Many2one("hr.employee", required=True)
    company_id = fields.Many2one("res.company", string="Company", related="bonus_batch_id.company_id")
    bonus_batch_id = fields.Many2one(
        comodel_name="bonus.batch", string="Bonus Batch ID"
    )

    bonus_amount = fields.Float(string="Bonus Amount")

    state = fields.Selection(
        string="State",
        related="bonus_batch_id.state"
    )

    month = fields.Selection(related="bonus_batch_id.month", string="Month")
    year = fields.Selection(related="bonus_batch_id.year", string="Year")

    transaction_type = fields.Selection(related="bonus_batch_id.transaction_type", string="Transaction Type")
    status = fields.Selection([   
            ("deducted", "Paid"),
            ("not_deducted", "Not Paid")
        ],
        string="Payment Status",
        default="not_deducted",
        tracking=True,)