from odoo import fields, models, api, _
import datetime
from datetime import datetime, date, time
import calendar

class LoanModify(models.Model):
    _name = "misl.loan.modify"
    _description = "Loan Modification"

    employee_id = fields.Many2one('hr.employee', string='Employee', tracking=True)
    company_id = fields.Many2one(string='Company', related='employee_id.company_id')
    department_id = fields.Many2one(string='Department', related='employee_id.department_id')
    designation = fields.Many2one(string='Job Position', related='employee_id.job_id')
    emp_id = fields.Char(string='Employee Id', related='employee_id.emp_id')
    operating_unit = fields.Many2one(string='Operating Unit', related='employee_id.operating_unit_id')
    status = fields.Char(String='Status', default='Not Paid')
    loan_account = fields.Many2one('account.account', string='Loan Account')
    cash_account_id = fields.Many2one('account.account', string='Cash Account')
    journal_id = fields.Many2one('account.journal', string='Journal')
    state = fields.Selection([('draft','Draft'),('submit','Approval Pending'),('approved','Approved'),
        ('cancel','Cancelled'),('disbursed','Disbursed')], default='draft', string="State")


#################################################### Compute Period #######################################################################################

    def get_years():
        year_list = []
        for i in range(2015, 2099):
            year_list.append((str(i), str(i)))
        return year_list


    month = fields.Selection(
            [('1','January'),('2','February'),('3','March'),('4','April'),('5','May'),('6','June'),
            ('7','July'),('8','August'),('9','September'),('10','October'),('11','November'),
            ('12','December'),],string="Month")
    
    year = fields.Selection(get_years(), string='Year')

    date_start = fields.Date(string='Date From')
    date_end = fields.Date(string='Date To')

    @api.onchange('month','year')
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

                period_start_str = conf_start_date + '-' + str(start_month)  + '-' + str(start_year)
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

                period_end_str = conf_end_date + '-' + str(end_month)  + '-' + str(end_year)
                period_end_date = datetime.strptime(period_end_str, '%d-%m-%Y')
                


                rec.date_end = period_end_date.replace(day=int(conf_end_date))

                vals = {'date_start' : rec.date_start, 'date_end' : rec.date_end}
   
                return vals


######################################################################################################################


    def action_submit(self):
        for rec in self:
            rec.state = 'submit'

    def action_approve(self):
        for rec in self:
            rec.state = 'approved'

    def action_disburse(self):
        for rec in self:
            if rec.type_of=='adjustment':
                for line in rec.loan_id.breakdown_line:
                    if line.status!='deducted':
                        line.status = 'deducted'
                rec.loan_id.total_deducted_amount = rec.loan_id.total_payable
                rec.loan_id.total_payable = 0.0
                rec.loan_id.total_due_amount = 0.0
                rec.state = 'disbursed'

            else:
                if rec.type_of=='schedule_amount':
                    # flag = 0
                    for line in rec.loan_id.breakdown_line:
                        if line.month and line.year and rec.month and rec.year:
                            if (rec.month == line.month and rec.year == line.year):
                                line.status='hold'
                                tenure = len(rec.loan_id.breakdown_line)
                                last_month_of_loan = rec.loan_id.breakdown_line[tenure - 1].month
                                year_of_loan = rec.loan_id.breakdown_line[tenure - 1].year
                                sl_no = rec.loan_id.breakdown_line[tenure - 1].serial_no


                                if last_month_of_loan == '12':
                                    month = '1'
                                    year = str(int(year_of_loan) + 1)
                                else:
                                    month = str(int(last_month_of_loan) + 1)
                                    year = year_of_loan

                        
                                values =   {'serial_no' : sl_no + 1,
                                            'month' : month,
                                            'year' : year,
                                            'amount' : line.amount,
                                            'status' : 'not_deducted'}


                                new_breakdown_line = rec.loan_id.breakdown_line.create(values)
                                rec.loan_id.breakdown_line = [(4, new_breakdown_line.id, 0)]
                                rec.state = 'disbursed'

                                                       
                       
                        

                
    def action_cancel(self):
        for rec in self:
            rec.state = 'cancel'

    @api.onchange('employee_id')
    def _onchange_employee_id(self):
        for rec in self:
            return {'domain': {'loan_id': [('employee_id','=',rec.employee_id.id), ('state', '=', 'disbursed'), ('status', 'in', ('not_paid', 'partially_paid'))]}}

    loan_id = fields.Many2one('misl.loan', string='Loan')
    name = fields.Char(string='Ref', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    date = fields.Date(string='Loan Applied', related='loan_id.date')
    installment_amount = fields.Float(string='Installment Amount', related='loan_id.installment_amount')
    current_due = fields.Float(string='Current Due', related='loan_id.total_due_amount')
    type_of = fields.Selection([('adjustment','Adjustment Amount'),('schedule_amount','Schedule Amount')], string='Change Type')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('misl.loan.modify.sequence_number') or _('New')
        records = super().create(vals_list)
        for record in records:
            if record.month and record.year:
                period = record.compute_period()
                record.date_start = period.get('date_start')
                record.date_end = period.get('date_end')
        return records
