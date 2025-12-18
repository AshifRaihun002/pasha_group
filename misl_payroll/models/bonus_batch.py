from datetime import datetime, time, timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
import calendar


class BonusBatch(models.Model):
    _name = "bonus.batch"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"
    _description = "Employee Bonus Batch"
    _rec_name = "name"

    name = fields.Char(
        string="Name",
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code(
            "bonus.batch"
        ),
    )
    bonus_ids = fields.Many2many(
        string="Employee Bonus", comodel_name="misl.bonus", store=True, copy=False
    )
    
    employee_ids = fields.Many2many(comodel_name="hr.employee", store=True)
    company_id = fields.Many2one("res.company", string="Company", required=True)

    total = fields.Char(string="Total Advance", compute="_compute_total")

    state = fields.Selection(
        [   
            ("draft", "Draft"),
            ("generated", "Generated"),
            ("confirm", "Confirm"),
            ("approved", "Approved"),
            ("disbursed", "Disbursed"),
            ("cancel", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
    )


    date = fields.Date(string="Date")
    date_start = fields.Date(string="From Date")
    date_end = fields.Date(string="To Date")
    bonus_pay_date = fields.Date(
        string="Payment Date", required=True, default=fields.Date.today()
    )


    transaction_type = fields.Selection(
        string='Transaction Type',
        required=True,        
        selection=[('expense', 'Expense'), ('payroll', 'Payroll')]
    )
    debit_account_id = fields.Many2one('account.account', string="Debit Account")
    credit_account_id = fields.Many2one('account.account', string="Credit Account")
    journal_id = fields.Many2one('account.journal', string="Journal")    
    move_id = fields.Many2one('account.move', 'Accounting Entry', readonly=True, copy=False)

    pay_date = fields.Date(
        string="Payment Date", required=True, default=fields.Date.today()
    )

    operating_unit_id = fields.Many2one('operating.unit', string='Operating Unit',domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]")
    department_id = fields.Many2one("hr.department", string="Department")

    bonus_amount_type = fields.Selection(
        [("fixed","Fixed"),
         ("percentage","Percentage")],
         string="Amount Type",
    )

    percentage = fields.Float(string="Bonus Percentage", readonly=True)
    fixed_amount = fields.Float(string="Bonus Amount")

    bonus_config_id = fields.Many2one('bonus.config', string="Bonus Configuration")
    total = fields.Float(string="Total Amount")



#################################################### compute domain ########################################################

    @api.onchange('company_id', 'department_id', 'operating_unit_id')
    def set_employee_domain(self):
        domain = []
        if not self.company_id:
            domain="['|', ('contract_id.state', '=', 'open'), ('company_id', '=', False)]"

        elif self.company_id and not self.operating_unit_id and not self.department_id:
            domain="[('contract_id.state', '=', 'open'), ('company_id', '=', company_id)]"

        elif self.company_id and self.operating_unit_id and not self.department_id:
            domain="[('contract_id.state', '=', 'open'), ('company_id', '=', company_id), ('operating_unit_id', '=', operating_unit_id)]"

        elif self.company_id and self.operating_unit_id and self.department_id:
             domain="[('contract_id.state', '=', 'open'), ('company_id', '=', company_id), ('operating_unit_id', '=', operating_unit_id), ('department_id', '=', department_id)]"

        elif self.company_id and not self.operating_unit_id and self.department_id:
             domain="[('contract_id.state', '=', 'open'), ('company_id', '=', company_id), ('department_id', '=', department_id)]"
       
        else:
            domain="[('contract_id.state', '=', 'open')]"

        
        return {'domain':{'employee_ids':domain}}



    @api.onchange('company_id', 'department_id')
    def set_operating_unit_domain(self):
        domain = []

        if self.company_id and not self.department_id:
            domain = "[('company_id', '=', company_id)]"

        elif self.company_id and self.department_id:
            self.operating_unit_id = self.department_id.operating_unit_id

        else:
            domain = "[('company_id', '=', False)]"

        
        return {'domain':{'operating_unit_id':domain}}



    
    @api.onchange('company_id','operating_unit_id')
    def set_department_domain(self):
        domain = []

        if self.company_id and not self.operating_unit_id:
            domain = "[('company_id', '=', company_id)]"

        elif self.company_id and self.operating_unit_id:
            domain = "[('company_id', '=', company_id), ('operating_unit_id', '=', operating_unit_id)]"

        else:
            domain = "[('company_id', '=', False)]"

        
        return {'domain':{'department_id':domain}}


#################################################### Compute Period #######################################################################################

    def get_years():
        year_list = []
        for i in range(2015, 2099):
            year_list.append((str(i), str(i)))
        return year_list


    month = fields.Selection(
            [('1','January'),('2','February'),('3','March'),('4','April'),('5','May'),('6','June'),
            ('7','July'),('8','August'),('9','September'),('10','October'),('11','November'),
            ('12','December'),],string="Month", required=True)
    
    year = fields.Selection(get_years(), string='Year',required=True)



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



    ##################################### Approval Module Integration ###############################################


    bonus_type = fields.Selection(
        [
            ("bonus_batch", "Bonus Batch"),
        ],
        default="bonus_batch",
        string="Bonus Batch",
        required=True,
    )

    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', domain="[('approval_type', '=', 'bonus_batch')]"
    )

    stage_id = fields.Many2one(
        "approval.line", "Approval Stage", copy=False, tracking=True,
        domain="[('config_id', '=', approval_config_id), ('config_id', '!=', False)]"
    )

    # next_stage_id = fields.Many2one(related="stage_id.next_stage_id", string="Next Stage")
    allow_to_pay = fields.Boolean(string="Allow to Pay", related="approval_config_id.allow_to_pay")


    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        return self.env["approval.config"].search([], order=order)



    @api.onchange("bonus_type")
    def onchange_type_id(self):
        for rec in self:
            domain_approval_conf = [("approval_type", "=", rec.bonus_type)]
            rec.stage_id = (
                self.env["approval.config"].search(domain_approval_conf, limit=1).id
            )


    # is_final = fields.Boolean(
    #     string='Is Final',
    #     compute="_compute_is_final",
    # )

    # def _compute_is_final(self):
    #     for records in self:
    #         if records.stage_id.final_stage:
    #             records.is_final = True
    #         else:
    #             records.is_final = False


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

    

    def count_months(self, bonus_pay_date, contract_start_date):
        if bonus_pay_date and contract_start_date:
            return ((bonus_pay_date.year - contract_start_date.year) * 12 +
                    (bonus_pay_date.month - contract_start_date.month))


    def action_append(self, all=False):
        total = 0
        bonus_list = []
        domain = [
            ("job_status", "not in", ["terminate", "resign"]),
            ("company_id", "=", self.company_id.id),
            ("contract_id.state", "=", "open"),
        ]
        existing_employees = self.bonus_ids.mapped("employee_id.id")

        employees_all = (
            self.env["hr.employee"]
            .search(domain)
            .filtered(lambda r: r.id not in existing_employees)
            .filtered(lambda r: r.contract_id and r.contract_id.active)
        )

        for rec in self:
            percentages = []
            existing_employees = rec.bonus_ids.mapped("employee_id.id")
            if all:
                looper = employees_all
            else:
                looper = rec.employee_ids.filtered(
                    lambda r: r.id not in existing_employees
                )

            if len(rec.employee_ids or looper) > 0:
                for persons in looper:
                    if rec.bonus_amount_type == "fixed":
                        bonus_amount = rec.fixed_amount
                    else:
                        if rec.bonus_amount_type == "percentage" and rec.bonus_config_id:
                            if persons.contract_id and persons.contract_id.state == 'open':
                                job_duration = self.count_months(datetime.today(), persons.contract_id.date_start)
                            else:
                                job_duration = 0.0
                    
                            if job_duration > 0 and rec.bonus_config_id:
                                for lines in rec.bonus_config_id.slab_ids:
                                    if lines.from_month <= job_duration <= lines.to_month:
                                        percentages.append(lines.percentage)

                                    else:
                                        if lines.from_month <= job_duration and lines.continued:
                                            percentages.append(lines.percentage)

                            percentage = sorted(percentages)[0] if percentages else 0.0

                            bonus_amount = round((persons.contract_id.wage * 0.5) * (percentage / 100))
                    
                    bonus_list.append(bonus_amount)

                    vals = {
                        "bonus_batch_id": rec.id,
                        "employee_id": persons.id,
                        "company_id": persons.company_id.id,
                        "bonus_amount": bonus_amount,
                    }

                    bonus_line = rec.bonus_ids.create(vals)
                    rec.bonus_ids = [(4, bonus_line.id, 0)]

            for item in bonus_list:
                total = total + item
            rec.total = total 

                

    def finalize(self):
        for rec in self:
            rec.bonus_ids.filtered(lambda x: x.is_error).write(
                {"state": "error"}
            )
            rec.action_append(False)
            rec.state = "generated"


    def action_confirm(self):
        for rec in self:
            rec.state = "confirm"



    def action_approve(self):
        for records in self:
            if self.env.user == records.employee_ids.user_id:
                    raise UserError(_('You cannot approve your own request.'))

            approval_config = self.env["approval.config"].search([("approval_type", "=", 'bonus_batch')], limit=1)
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
                "state": "approved" if not has_next_stage else "confirm",
                "stage_id": next_stage.id,
            })

            if not has_next_stage:
                res = records.write(  # noqa
                    {
                        "state": "confirm",
                        "stage_id": next_stage.id,
                    }
                )
            else:
                vals = records.write(  # noqa
                    {"state": "approved", "stage_id": next_stage.id}
                )



    def action_cancel(self):
        for records in self:
            if self.env.user == records.employee_ids.user_id:
                raise UserError(_('You cannot cancel your own request.'))
            for records in self:
                records.state = 'cancel'

###############################################################################################################################

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        for record in records:
            period = record.compute_period()
            record.date_start = period.get('date_start')
            record.date_end = period.get('date_end')
        return records

        
        for employee in res_id.employee_ids:
            bonus_recs = self.env['misl.bonus'].search([('month','=', vals['month']),
                                                            ('year','=', vals['year']),
                                                            ('employee_id', '=', employee.id)])

            if bonus_recs:
                raise UserError(_("Bonus cannot be given to an employee more than once in a month."))
        return res_id




    def action_disburse(self):
        if self.transaction_type == 'payroll':
            line_status = []
            for line in self.bonus_ids:
                if line.status == 'deducted':
                    line_status.append(0)
                else:
                    line_status.append(1)
            if all(line_status):
                self.state = 'disbursed'

        if self.transaction_type == 'expense':

            if not self.debit_account_id or not self.credit_account_id or not self.journal_id:
                raise UserError("You must enter Account and Journal informations ")
            if  self.bonus_ids:
                amount = sum([int(i) for i in self.bonus_ids.mapped('bonus_amount')])
                bonus_name = self.name
                reference = self.name
                journal_id = self.journal_id.id
                debit_account_id = self.debit_account_id.id
                credit_account_id = self.credit_account_id.id

                debit_vals = {
                    'name': bonus_name,
                    'account_id': debit_account_id,
                    'journal_id': journal_id,
                    'date': self.pay_date,
                    'debit': amount > 0.0 and amount or 0.0,
                    'credit': amount < 0.0 and -amount or 0.0,
                }
                
                credit_vals = {
                    'name': bonus_name,
                    'account_id': credit_account_id,
                    'journal_id': journal_id,
                    'date': self.pay_date,
                    'debit': amount < 0.0 and -amount or 0.0,
                    'credit': amount > 0.0 and amount or 0.0,
                }
                vals = {
                    'company_id': self.company_id.id,
                    'narration': bonus_name,
                    'ref': reference,
                    'journal_id': journal_id,
                    'date': self.pay_date,
                    'line_ids': [(0, 0, debit_vals), (0, 0, credit_vals)]
                }

                move = self.env['account.move'].create(vals)
                move.action_post()

                if move:
                    for bonus_line in self.bonus_ids:
                        bonus_line.write({'status': 'deducted'}) 
                    self.write({'state': 'disbursed'})
                    self.write({'move_id': move.id})
