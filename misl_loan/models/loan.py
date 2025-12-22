from email.policy import default
from unicodedata import name
from odoo import fields, models, api, _
import datetime
import calendar
from datetime import datetime, date, time 
from calendar import monthrange
from odoo.exceptions import UserError, ValidationError

# employees = []
def get_years():
    year_list = []
    for i in range(2015, 2099):
        year_list.append((str(i), str(i)))
    return year_list

def is_leap_Year(y):
    if y % 400 == 0:
        return True
    if y % 100 == 0:
        return False
    if y % 4 == 0:
        return True
    else:
        return False

def date_calculate(date,month_option,month,year):
    dt = date
    if month_option=='previous':
        if month=='1':
            mon = 12
            yr = int(year)-1
        else:
            mon = int(month)-1
            yr = int(year)
        if date> calendar.monthrange(int(year), mon)[1]:
            dt = calendar.monthrange(int(year), mon)[1]
        else:
            dt = date
        calculated_date = {
            'year' : yr,
            'month' : mon,
            'day' : int(dt)
        }
        return calculated_date

    elif month_option=='current':
        if date> calendar.monthrange(int(year), int(month))[1]:
                dt = calendar.monthrange(int(year), int(month))[1]
        else:
            dt = date
        calculated_date = {
            'year' : int(year),
            'month' : int(month),
            'day' : int(dt)
        }
        return calculated_date

    elif month_option=='next':
        dt = date
        if month=='11':
            mon = 12
        else:
            mon = (int(month)+1)%12

        if month=='12':
            yr = int(year)+1
        else:
            yr = int(year)

        if date> calendar.monthrange(int(yr), mon)[1]:
            dt = calendar.monthrange(int(yr), mon)[1]
        else:
            dt = date

        calculated_date = {
            'year' : yr,
            'month' : mon,
            'day' : int(dt)
        }
        return calculated_date

class Loan(models.Model):
    _name = "misl.loan"
    _description = "Employee Loan"
    _inherit = ['mail.thread']

    def _get_domain(self):
        employees = []
        contracts = self.env['hr.contract.history'].sudo().search([('contract_id.state','=','open')])
        for contract in contracts:
            if contract.employee_id.job_status=='permanent':
                employees.append(contract.employee_id.id)
        return [('id', 'in', employees)]        

    name = fields.Char(string='Ref', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string='Employee', domain= lambda self: self._get_domain(), tracking=True)
    company_id = fields.Many2one(string='Company', related='employee_id.company_id')
    department_id = fields.Many2one(string='Department', related='employee_id.department_id')
    designation = fields.Many2one(string='Job Position', related='employee_id.job_id')
    emp_id = fields.Char(string='Employee Id', related='employee_id.emp_id')
    operating_unit = fields.Many2one(string='Operating Unit', related='employee_id.operating_unit_id')
    custom_field = fields.Boolean(string='Custom Field', default=False)
    status = fields.Selection([('not_paid','Unpaid'),
                                ('fully_paid','Fully Paid'),
                                ('partially_paid','Partially Paid')], default='not_paid')

    date = fields.Date(string='Date Applied', default=date.today())
    loan_type = fields.Selection([
        ('general', 'General'),
        ('pf', 'PF'),
    ], string='Loan Type', tracking=True)
    tenure = fields.Integer(string='Tenure (Months)', tracking=True)
    loan_amount = fields.Float(string='Loan Amount', tracking=True)
    interest_rate = fields.Float(string='Interest Rate (%)')
    interest_amount = fields.Float(string='Interest Amount')
    guarantor = fields.Many2one('hr.employee', string='Employee')
    installment_amount = fields.Float(string='Installment Amount', compute='_compute_installment_amount')
    total_payable = fields.Float(string='Total Payable', compute='_compute_total_payable')
    description = fields.Text('Description')
    state = fields.Selection([('draft','Draft'),('submit','Approval Pending'),('approved','Approved'),
        ('cancel','Cancelled'),('disbursed','Disbursed')], default='draft', string="State")
    disbursement_date = fields.Date(string='Loan Disbursement Date', tracking=True)
    loan_deduct_month = fields.Selection(
            [('1','January'),('2','February'),('3','March'),('4','April'),('5','May'),('6','June'),
            ('7','July'),('8','August'),('9','September'),('10','October'),('11','November'),
            ('12','December'),],string="Loan Deduct From Month", tracking=True)
    
    loan_deduct_year = fields.Selection(
        get_years(), string='Loan Deduct From Year', tracking=True)
    breakdown_line = fields.One2many('misl.loan.breakdown', 'line_id', string='Breakdown Lines')
    total_deducted_amount = fields.Float(string='Total Deducted Amount', compute='_compute_total_deducted')
    total_due_amount = fields.Float(string='Total Due Amount', compute='_compute_total_due')
    allow_over_limit = fields.Boolean(string='Allow Over Limit')
    limit = fields.Float(string='Loan Limit')
    loan_account = fields.Many2one('account.account', string='Loan Account')
    cash_account_id = fields.Many2one('account.account', string='Cash Account')
    journal_id = fields.Many2one('account.journal', string='Journal')
    move_id = fields.Many2one('account.move', string='Move Id')

    @api.onchange('limit', 'loan_amount','allow_over_limit')
    def onchange_loan_amount(self):
        for rec in self:
            if rec.allow_over_limit==False or rec.allow_over_limit==None:
                if rec.limit < rec.loan_amount:
                    raise ValidationError(_('Requested loan amount exceeds the limit'))    
            else:
                pass

    
    def create_journal(self):
        move_line_1 = {
            'name': self.employee_id.name,
            'account_id': self.loan_account.id,
            'debit': 0,
            'credit': self.loan_amount,
            'partner_id': False,
        }
        move_line_2 = {
            'name': self.employee_id.name,
            'account_id': self.cash_account_id.id,
            'debit': self.loan_amount,
            'credit': 0,
            'partner_id': False,
        }
        move_vals = {
            'ref': self.name,
            'date': self.disbursement_date or False,
            'journal_id': self.journal_id.id,
            'line_ids': [(0, 0, move_line_1), (0, 0, move_line_2)],
        }
        move = self.sudo().env['account.move'].create(move_vals)
        move.action_post()

        self.move_id = move.id
        

    @api.onchange('loan_amount','interest_rate')
    def onchange_interest_amount(self):
        for rec in self:
            rec.interest_amount = rec.loan_amount * (rec.interest_rate/100)

    @api.onchange('loan_type')
    def onchange_loan_type(self):
        wage = 0.0
        pf = 0.0
        for rec in self:
            conf = self.env['misl.loan.config'].sudo().search([('loan_type','=',rec.loan_type)],limit=1)
            
            contracts = self.env['hr.contract'].sudo().search([('employee_id','=',rec.employee_id.id)])
            if conf:
                for contract in contracts:
                    if contract.state=='open':
                        wage = contract.wage
                        pf = rec.employee_id.sudo().total_pf_till_date
                        break
                    else:
                        wage = 0.0
                        pf = rec.employee_id.sudo().total_pf_till_date
                
                loan_limit = conf.loan_limit_set(wage,pf)

                if wage and loan_limit:
                    if rec.loan_type == 'general':
                        rec.limit = wage * loan_limit

                    elif rec.loan_type == 'pf':
                        employee_pf = rec.employee_id.sudo().total_pf_till_date
                        rec.limit = employee_pf * loan_limit

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('misl.loan.sequence_number') or _('New')
        records = super().create(vals_list)
        return records


    @api.depends('loan_amount', 'interest_rate')
    def _compute_total_payable(self):
        for rec in self:
            rec.total_payable = rec.loan_amount + (rec.loan_amount * (rec.interest_rate / 100))

    
    @api.depends('total_payable', 'tenure')
    def _compute_installment_amount(self):
        for rec in self:
            if rec.tenure!=0:
                installment_amount = rec.total_payable/rec.tenure
                rec.installment_amount = installment_amount
            else:
                rec.installment_amount = rec.loan_amount

    @api.depends('breakdown_line')
    def _compute_total_deducted(self):
        for rec in self:
            sum = 0
            for lines in rec.breakdown_line:
                if lines.status == 'deducted':
                    sum = sum + lines.amount
            rec.total_deducted_amount = sum

    @api.depends('breakdown_line')
    def _compute_total_due(self):
        for rec in self:
            rec.total_due_amount = rec.total_payable - rec.total_deducted_amount
            if rec.total_due_amount == 0:
                rec.status = "fully_paid"
            elif rec.total_due_amount == rec.total_payable:
                rec.status = "not_paid"
            else:
                rec.status = "partially_paid"

    def action_breakdown(self):
        self.custom_field = True
        for rec in self:
            chck = str(rec.disbursement_date)
            if int(rec.loan_deduct_month)<int(datetime.strptime(chck, '%Y-%m-%d').strftime('%m')) and int(rec.loan_deduct_year)==int(datetime.strptime(chck, '%Y-%m-%d').strftime('%Y')):
                raise ValidationError(_('Deduction date cannot be before disbursement date!'))
            
            obj = self.env['hr.payslip'].sudo().search([('month','=',rec.loan_deduct_month),
                    ('year','=',rec.loan_deduct_year), ('employee_id', '=', rec.employee_id.id)])
            if obj:
                raise ValidationError(_('Payslip already generated for the selected month.'))

            conf = self.env['res.config.settings'].sudo().search([])
            start_date = None
            start_month = None
            end_date = None
            end_month = None
    
            for confs in conf:
                start_date = confs.start_date
                start_month = confs.start_month
                end_date = confs.end_date
                end_month = confs.end_month
            if start_date==0 or end_date==0 or start_month==None or end_month==None:
                raise ValidationError(_('Please set payroll period in the configuration menu!'))

            else:

                mon = int(rec.loan_deduct_month)
                year =int(rec.loan_deduct_year)
                breakdown_lines = self.env['misl.loan.breakdown']
                for line in range(1,rec.tenure+1):
                    val={
                        'serial_no' : line,
                        'month' : str(mon),
                        'year' : str(year),
                        'amount' : rec.installment_amount,
                        'employee_id': rec.employee_id.id,
                        }

                    breakdown_obj =self.env['misl.loan.breakdown'].create(val)
                    breakdown_lines += breakdown_obj
                    
                    calculated_start_date = date_calculate(start_date,start_month,str(mon),str(year))
                    calculated_end_date = date_calculate(end_date,end_month,str(mon),str(year))
                    calculated_start_day = calculated_start_date['day']
                    calculated_end_day = calculated_end_date['day']                      

                    if mon==12:
                        mon = 1
                        year = year+1
                    else:
                        mon = mon+1
                    
                    if calculated_start_day> calendar.monthrange(int(year), int(calculated_start_date['month']))[1]:
                        dt_start = calendar.monthrange(int(calculated_start_date['year']), int(calculated_start_date['month']))[1]
                    else:
                        dt_start = calculated_start_day

                    if calculated_end_day> calendar.monthrange(int(year), int(calculated_end_date['month']))[1]:
                        dt_end = calendar.monthrange(int(calculated_end_date['year']), int(calculated_end_date['month']))[1]
                    else:
                        dt_end = calculated_end_day
                    
                    breakdown_obj.period_start = date(int(calculated_start_date['year']),int(calculated_start_date['month']),int(dt_start))
                    breakdown_obj.period_end = date(int(calculated_end_date['year']),int(calculated_end_date['month']),int(dt_end))

            rec.breakdown_line = [(6, 0, breakdown_lines.ids)]



    ##################################### Approval Module Integration ###############################################


    loan_approval_type = fields.Selection(
        [
            ("misl_loan", "Loan"),
        ],
        default="misl_loan",
        string="Loan",
        required=True,
    )


    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', domain="[('approval_type', '=', 'employee_loan')]"
    )

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage", copy=False, tracking=True,
        domain="[('config_id', '=', approval_config_id), ('config_id', '!=', False)]"
    )


    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        return self.env["approval.config"].search([], order=order)



    @api.onchange("loan_approval_type")
    def onchange_type_id(self):
        for rec in self:
            domain_approval_conf = [("approval_type", "=", rec.loan_approval_type)]
            rec.stage_id = (
                self.env["approval.config"].search(domain_approval_conf, limit=1).id
            )


    is_final = fields.Boolean(
        string='Is Final',
        compute="_compute_is_final",
    )

    is_user_approver = fields.Boolean(
        "Can Approve",
        default="False",
        compute='_compute_is_user_approver'
    )

    @api.depends('stage_id.user_ids')
    def _compute_is_user_approver(self):
        for rec in self:
            is_erp_manager = False
            has_approval_access = self.env.user in rec.stage_id.user_ids

            # Check if the current user is in the 'erp_manager' group
            erp_manager_group = self.env.ref('base.group_erp_manager')
            if erp_manager_group and self.env.user in erp_manager_group.users:
                is_erp_manager = True

            rec.is_user_approver = has_approval_access or is_erp_manager
    

    def action_submit(self):
        for rec in self:
            if rec.state=='draft':
                rec.state = 'submit'

    def action_disburse(self):
        for rec in self:
            if not rec.loan_account or not rec.cash_account_id or not rec.journal_id:
                raise ValidationError(_('Please set required accounts information below!'))
            if rec.state=='approved':
                rec.create_journal()
                rec.state = 'disbursed'


    def action_approve(self):
        for records in self:
            if self.env.user == records.employee_id.user_id:
                    raise UserError(_('You cannot approve your own request.'))
            approval_config = self.env["approval.config"].search([("approval_type", "=", 'employee_loan')], limit=1)
            if not approval_config:
                raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))

            current_stage_sequence = records.stage_id.sequence
            # Find the next stage based on the current stage's sequence
            next_stages = self.env['approval.line'].sudo().search(
                [
                    ('config_id', '=', approval_config.id),
                    ('sequence', '>', current_stage_sequence),
                ],
                order='sequence asc',
            )

            next_stage = next_stages[0] if next_stages else next_stages
            has_next_stage = True if len(next_stages) == 1 else False
            records.sudo().write({
                "state": "approved" if not has_next_stage else "submit",
                "stage_id": next_stage.id,
            })

            if not has_next_stage:
                res = records.write(  # noqa
                    {
                        "state": "submit",
                        "stage_id": next_stage.id,
                    }
                )

            else:
                vals = records.write(  # noqa
                    {"state": "approved", "stage_id": next_stage.id}
                )
    # def action_approve(self):
    #     for records in self:
    #         if self.env.user == records.employee_ids.user_id:
    #                 raise UserError(_('You cannot approve your own request.'))
    #
    #         approval_config = self.env["approval.config"].search([("approval_type", "=", 'bonus_batch')], limit=1)
    #         if not approval_config:
    #             raise ValidationError(_("No Approval Data Added to Approval Config. Please Add Data to Proceed."))
    #
    #         current_stage_sequence = records.stage_id.sequence
    #         # Find the next stage based on the current stage's sequence
    #         next_stages = self.env['approval.line'].sudo().search(
    #             [
    #                 ('config_id', '=', approval_config.id),
    #                 ('sequence', '>', current_stage_sequence),
    #             ],
    #             order='sequence asc',
    #         )
    #         next_stage = next_stages[0] if next_stages else next_stages
    #         has_next_stage = True if len(next_stages) == 1 else False
    #         records.sudo().write({
    #             "state": "approved" if not has_next_stage else "confirm",
    #             "stage_id": next_stage.id,
    #         })
    #
    #         if not has_next_stage:
    #             res = records.write(  # noqa
    #                 {
    #                     "state": "confirm",
    #                     "stage_id": next_stage.id,
    #                 }
    #             )
    #         else:
    #             vals = records.write(  # noqa
    #                 {"state": "approved", "stage_id": next_stage.id}
    #             )

    def action_cancel(self):
        for records in self:
            if self.env.user == records.employee_id.user_id:
                raise UserError(_('You cannot cancel your own request.'))
            for records in self:
                records.state = 'cancel'

###############################################################################################################################



class breakdown(models.Model):
    _name = "misl.loan.breakdown"
    _description = "Loan Breakdown"

    line_id = fields.Many2one('misl.loan', string='Loan Breakdown', ondelete="cascade")
    serial_no = fields.Integer(string="SI")
    month = fields.Selection(
            [('1','January'),('2','February'),('3','March'),('4','April'),('5','May'),('6','June'),
            ('7','July'),('8','August'),('9','September'),('10','October'),('11','November'),
            ('12','December'),],string="Month")

    year = fields.Selection(
        get_years(), string='Year')
    period_start = fields.Date(string="Start Date")
    period_end = fields.Date(string="End Date")
    amount = fields.Float(string="Amount")
    state = fields.Selection(string="Loan Status",related='line_id.state')
    employee_id = fields.Many2one('hr.employee', string="Employee")
    status = fields.Selection([('not_deducted', 'Not Deducted'),('deducted', 'Deducted'),
            ('adjusted','Adjusted'),('hold','Hold Request')],string="Status", default='not_deducted')


    
    #################################################### Compute Period #######################################################################################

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


                rec.period_start = period_start_date.replace(day=int(conf_start_date))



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
                


                rec.period_end = period_end_date.replace(day=int(conf_end_date))

                vals = {'date_start' : rec.period_start, 'date_end' : rec.period_end}
   
                return vals


######################################################################################################################

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record, vals in zip(records, vals_list):
            if vals.get('month') and vals.get('year'):
                period = record.compute_period()
                record.period_start = period.get('date_start')
                record.period_end = period.get('date_end')
        return records



    
