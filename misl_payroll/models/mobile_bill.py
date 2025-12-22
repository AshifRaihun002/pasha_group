from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import calendar
from odoo.exceptions import UserError, ValidationError


class MISLMobileBill(models.Model):
    _name = 'mobile.bill'

    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    amount = fields.Float(string='Amount')
    status = fields.Selection([
        ('not_counted', 'Not Counted'),
        ('counted', 'Counted')
    ], string='Payroll Status', default='not_counted', copy=False)

    company_id = fields.Many2one('res.company', related='employee_id.company_id')
    department_id = fields.Many2one('hr.department', related='employee_id.department_id')
    operating_unit_id = fields.Many2one('operating.unit', related='employee_id.operating_unit_id')
    job_position = fields.Many2one('hr.job', string='Job Position', copy=False, related='employee_id.job_id')
    emp_id = fields.Char(string='Employee ID', copy=False, related='employee_id.emp_id')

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

    date_start = fields.Date(string="From Date", readonly=True)
    date_end = fields.Date(string="To Date", readonly=True)

    @api.onchange('month', 'year')
    def compute_period(self):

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

    @api.constrains('amount')
    def check_negative_amount(self):
        for rec in self:
            if rec.amount < 0:
                raise ValidationError('Amount can not be negative')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            employee = None
            if vals.get('employee_id'):
                employee = self.env['hr.employee'].browse(vals['employee_id'])

            mb_rec = self.env['mobile.bill'].search([
                ('month', '=', vals.get('month')),
                ('year', '=', vals.get('year')),
                ('employee_id', '=', employee.id if employee else False)
            ])

            if mb_rec:
                raise UserError(_("Bill already exists for this period!"))

        records = super().create(vals_list)

        for rec in records:
            period = rec.compute_period()
            rec.date_start = period.get('date_start')
            rec.date_end = period.get('date_end')

        return records
