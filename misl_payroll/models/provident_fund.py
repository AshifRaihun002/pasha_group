from odoo import models, fields, api, _
import calendar
from datetime import datetime, time, timedelta
from odoo.exceptions import UserError, ValidationError


class ProvidentFund(models.Model):
    _name = "provident.fund"
    _order = "id desc"
    _description = "This model is used to keep track of employees' Provident Fund."
    _rec_name = "name"

    name = fields.Char(
        string="Name",
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code(
            "provident.fund"
        ),
    )

    employee_id = fields.Many2one('hr.employee', string="Employee Name")
    contract_id = fields.Many2one('hr.contract', string='Contract', required=True,
                                  help="The contract for which applied this input", related="employee_id.contract_id")
    pf_config_id = fields.Many2one('pf.config', string="PF Rule")
    payslip_line_id = fields.Many2one('hr.payslip.line', string='Payslip Line')

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("computed", "Computed"),
            ("confirm", "Confirmed"),
            ("cancel", "Cancelled")
        ],
        string="Status",
        default="draft",
        tracking=True,
    )

    pf_type_conf = fields.Selection(
        [
            ("pf", "Provident Fund"),
        ],
        default="pf",
        string="pf",
        required=True,
    )

    ##################################### Compute Period ###############################################

    def get_years():
        year_list = []
        for year in range(2015, 2099):
            year_list.append((str(year), str(year)))

        return year_list

    month = fields.Selection(
        [('1', 'January'),
         ('2', 'February'),
         ('3', 'March'),
         ('4', 'April'),
         ('5', 'May'),
         ('6', 'June'),
         ('7', 'July'),
         ('8', 'August'),
         ('9', 'September'),
         ('10', 'October'),
         ('11', 'November'),
         ('12', 'December'), ],
        string="Month")

    year = fields.Selection(get_years(), string='Year')

    date = fields.Date(string="Date")
    date_start = fields.Date(string="From Date")
    date_end = fields.Date(string="To Date")

    pf_computation_state = fields.Selection([('not_computed', 'Not Computed'),
                                             ('computed', 'Computed')], string="PF Computed", default='not_computed')

    @api.onchange('month', 'year')
    def compute_period(self):
        onchange_vals = {}
        for rec in self:
            conf_start_date = self.env['ir.config_parameter'].sudo().get_param('salary.advance.start_date')
            conf_start_month = self.env['ir.config_parameter'].sudo().get_param('salary.advance.start_month')

            conf_end_date = self.env['ir.config_parameter'].sudo().get_param('salary.advance.end_date')
            conf_end_month = self.env['ir.config_parameter'].sudo().get_param('salary.advance.end_month')

            if rec.year and rec.month and conf_start_date and conf_start_month:

                if conf_start_month == 'previous':
                    if rec.month == '1':
                        start_month = 12
                        start_year = int(rec.year) - 1
                    else:
                        start_month = int(rec.month) - 1
                        start_year = int(rec.year)

                elif conf_start_month == 'current':
                    start_month = int(rec.month)
                    start_year = int(rec.year)

                days_in_start_month = calendar.monthrange(start_month, start_month)[1]
                if int(conf_start_date) > days_in_start_month:
                    conf_start_date = str(days_in_start_month)

                period_start_str = conf_start_date + '-' + str(start_month) + '-' + str(start_year)
                period_start_date = datetime.strptime(period_start_str, "%d-%m-%Y").date()

                rec.date_start = period_start_date.replace(day=int(conf_start_date))

            if rec.year and rec.month and conf_end_date and conf_end_month:

                if conf_end_month == 'next':
                    if rec.month == '12':
                        end_month = 1
                        end_year = int(rec.year) + 1
                    else:
                        end_month = int(rec.month) + 1
                        end_year = int(rec.year)

                elif conf_end_month == 'current':
                    end_month = int(rec.month)
                    end_year = int(rec.year)

                days_in_end_month = calendar.monthrange(end_year, end_month)[1]
                if int(conf_end_date) > days_in_end_month:
                    conf_end_date = str(days_in_end_month)

                period_end_str = conf_end_date + '-' + str(end_month) + '-' + str(end_year)
                period_end_date = datetime.strptime(period_end_str, '%d-%m-%Y')

                rec.date_end = period_end_date.replace(day=int(conf_end_date))

                vals = {'date_start': rec.date_start, 'date_end': rec.date_end}
                return vals

    ##########################################################################################################
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # Convert date strings to date objects if pf_type is manual
            if vals.get('pf_type') == "manual":
                vals['date_start'] = datetime.strptime(vals['date_start'], "%Y-%m-%d").date()
                vals['date_end'] = datetime.strptime(vals['date_end'], "%Y-%m-%d").date()

            if vals.get('employee_id') and vals.get('date_start') and vals.get('date_end'):
                # Check for overlapping records
                start_date_overlap = self.env['provident.fund'].search([
                    ('employee_id', '=', vals['employee_id']),
                    ('date_start', '>=', vals['date_start']),
                    ('date_start', '<=', vals['date_end'])
                ])
                end_date_overlap = self.env['provident.fund'].search([
                    ('employee_id', '=', vals['employee_id']),
                    ('date_end', '>=', vals['date_start']),
                    ('date_end', '<=', vals['date_end'])
                ])

                if (start_date_overlap or end_date_overlap) and vals.get('pf_type') == 'manual':
                    raise UserError(_("Date overlaps with existing PF!"))

            # Find payslip line
            pf_payslip_line = self.env['hr.payslip.line'].search([('code', '=', 'PF')])
            for item in pf_payslip_line:
                if (item.slip_id.state == 'done' and
                        item.slip_id.employee_id.id == vals.get('employee_id') and
                        item.slip_id.month == vals.get('month') and
                        item.slip_id.year == vals.get('year')):
                    vals['payslip_line_id'] = item.id
                    break  # stop after first match

        records = super().create(vals_list)

        # Post-create validation: contract check
        for record in records:
            contract_exists = self.env['hr.contract'].search([
                ('employee_id', '=', record.employee_id.id),
                ('state', '=', 'open')
            ], limit=1)

            if contract_exists:
                if record.date_start < contract_exists.date_start:
                    raise UserError(_('No active contract for this employee during this period!'))
                if contract_exists.date_end and record.date_start >= contract_exists.date_end:
                    raise UserError(_('No active contract for this employee during this period!'))

        return records

    def confirm(self):
        for rec in self:
            rec.state = "confirm"

    def cancel(self):
        for rec in self:
            rec.state = "cancel"

    ####################################### Compute PF ###########################################

    monthly_deduction = fields.Float(string='Monthly Deduction')
    company_contribution = fields.Float(string='Company Contribution')
    total_pf_per_month = fields.Float(string="Total Amount(Per Month)")
    previous_pf = fields.Float(string='Previous Accumulation')
    total_pf_till_date = fields.Float(string='Total Amount (Till Date)')

    # manual_entry = fields.Boolean(string="Manual Entry")
    pf_type = fields.Selection(
        [('payroll', 'As per Payroll'),
         ('manual', 'Manual Entry')],
        string="PF Type", required=True, default='manual')

    manual_amount = fields.Float(string="Amount")

    def compute_pf(self):
        self._compute_monthly_deduction()
        self.state = 'computed'

    def count_months(self, payslip_date, contract_start_date):
        if payslip_date and contract_start_date:
            return ((payslip_date.year - contract_start_date.year) * 12 +
                    (payslip_date.month - contract_start_date.month))

    @api.depends('payslip_line_id')
    def _compute_monthly_deduction(self):
        for rec in self:
            if self.pf_type == "payroll":
                payslip = self.env['hr.payslip'].search([('employee_id', '=', self.employee_id.id),
                                                         ('month', '=', self.month),
                                                         ('year', '=', self.year),
                                                         ('state', '=', 'done')])
                if payslip:
                    pf_input = self.env['hr.payslip.line'].search([('slip_id', '=', payslip.id),
                                                                   ('code', '=', 'PF')])

                    sum_pf = 0
                    for item in pf_input:
                        sum_pf = sum_pf + abs(item.amount)
                        rec.monthly_deduction = sum_pf


            else:
                if self.pf_type == "manual":
                    rec.monthly_deduction = rec.manual_amount
