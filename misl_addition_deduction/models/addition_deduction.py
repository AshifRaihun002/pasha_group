from odoo import api, fields, models, _
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError, UserError

def get_years():
    year_list = []
    for i in range(2015, 2099):
        year_list.append((str(i), str(i)))
    return year_list


class AdditionDeduction(models.Model):
    _name = "addition.deduction"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    employee_id = fields.Many2one('hr.employee', string="Employee Name")
    department_id = fields.Many2one('hr.department', string='Department Name',tracking=True)
    operating_unit_id = fields.Many2one("operating.unit", string="Operating Unit")
    type = fields.Selection([("addition", "Addition"), ("deduction", "Deduction")], string="Type", required=True, )
    job_id = fields.Many2one('hr.job', 'Job Position')
    month = fields.Selection(
        [
            ("1", "January"),
            ("2", "February"),
            ("3", "March"),
            ("4", "April"),
            ("5", "May"),
            ("6", "June"),
            ("7", "July"),
            ("8", "August"),
            ("9", "September"),
            ("10", "October"),
            ("11", "November"),
            ("12", "December"),
        ],
        string="Month",
        required=True, default=lambda self: str(fields.Date.today().month))
    year = fields.Selection(get_years(), string='Year', default=lambda self: str(fields.Date.today().year))
    amount = fields.Float(string='Amount')
    company_id = fields.Many2one("res.company", string="Company", default=lambda self: self.env.company.id)
    note = fields.Html('Note')
    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('done', "Settle"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    is_used_pay = fields.Boolean(string="Used in Payslip", default=False)

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        if self.employee_id:
            self.department_id = self.employee_id.department_id
            self.operating_unit_id = self.employee_id.operating_unit_id
            self.job_id = self.employee_id.job_id

    def action_add_dee_confirm(self):
        for rec in self:
            if rec.state == 'cancel':
                raise models.UserError("You cannot confirm a cancelled request.")
            if rec.state == 'draft':
                rec.state = 'confirm'

    def action_add_dee_cancel(self):
        for rec in self:
            rec.state = 'cancel'
