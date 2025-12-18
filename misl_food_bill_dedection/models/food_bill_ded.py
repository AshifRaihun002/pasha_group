from odoo import api, fields, models, _
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError, UserError

# from odoo.fields import Selection


def get_years():
    year_list = []
    for i in range(2015, 2099):
        year_list.append((str(i), str(i)))
    return year_list


class FoodBillDeduction(models.Model):
    _name = "food.bill"
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', required=True, copy=False, tracking=True, readonly=True, default='/')
    employee_id = fields.Many2one('hr.employee', string="Employee Name", domain="[('id', 'in', allowed_employee_ids)]")
    department_id = fields.Many2one('hr.department', string='Department Name', tracking=True)
    operating_unit_id = fields.Many2one("operating.unit", string="Operating Unit")
    food_bill_ded = fields.Selection([
        ('reguler', 'Reguler'),
        ('irregular', 'Irregular'),
        ('not_applicable', 'Not Applicable')
    ], string="Food Bill Policy", tracking=True, default='irregular')
    irregular_food_days = fields.Integer(string="Irregular Food Days", default=0)
    job_id = fields.Many2one('hr.job', 'Job Position')
    empl_id = fields.Char(string="Employee ID")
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
    # amount = fields.Float(string='Amount')
    company_id = fields.Many2one("res.company", string="Company", default=lambda self: self.env.company.id)
    note = fields.Html('Note')
    state = fields.Selection([
        ('draft', "Draft"),
        ('confirm', "Confirm"),
        ('done', "Settle"),
        ('cancel', "Cancel"),
    ], default='draft', string="State", tracking=True, required=True, readonly=True)

    # is_used_pay = fields.Boolean(string="Used in Payslip", default=False)

    allowed_employee_ids = fields.Many2many(
        'hr.employee',
        string="Allowed Employees",
        default=lambda self: self._compute_allowed_employee_ids()
    )

    is_used_pay = fields.Boolean(string="Used in Payslip", default=False)

    def _compute_allowed_employee_ids(self):
        # Find all employees with open contract and food_bill_ded == irregular
        irregular_employees = self.env['hr.contract'].search([
            ('state', '=', 'open'),
            ('food_bill_ded', '=', 'irregular'),
            ('employee_id', '!=', False)
        ]).mapped('employee_id.id')
        return irregular_employees


    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        if self.employee_id:
            self.department_id = self.employee_id.department_id
            self.operating_unit_id = self.employee_id.operating_unit_id
            self.job_id = self.employee_id.job_id
            self.company_id = self.employee_id.company_id
            self.empl_id = self.employee_id.emp_id

    def action_food_bill_confirm(self):
        for rec in self:
            if rec.state == 'cancel':
                raise models.UserError("You cannot confirm a cancelled request.")
            if rec.state == 'draft':
                rec.state = 'confirm'
                rec.action_push_irregular_days_to_contract()

    def action_food_bill_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    def action_push_irregular_days_to_contract(self):
        for rec in self:

            if rec.food_bill_ded == 'irregular':
                # Find the contract of the employee
                contract = self.env['hr.contract'].search([
                    ('employee_id', '=', rec.employee_id.id),
                    ('state', '=', 'open')  # assuming only open contract is active
                ], limit=1)

                if contract:
                    contract.irregular_food_days = rec.irregular_food_days
                else:
                    raise UserError("No active contract found for this employee.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                requested_date = datetime.today().date()
                new_seq = self.env['ir.sequence'].next_by_code('food.bill', requested_date) or '/'
                vals['name'] = new_seq
        records = super().create(vals_list)
        return records
