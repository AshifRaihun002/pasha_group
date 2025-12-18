# -*- coding: utf-8 -*-
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError


class HrContract(models.Model):
    _inherit = ["hr.contract"]

    # company_id = fields.Many2one(
    #     "res.company", related="employee_id.company_id", required=True
    # )

    bank_name = fields.Char(string="Bank Name P.", store=True)
    account_no = fields.Char(string="Bank Account", store=True)
    job_status = fields.Selection(
        [
            ("probation", "Probation"),
            ("permanent", "Permanent"),
            ("contractual", "Contractual"),
            ("hourly", "Hourly"),
            # ("apprentice", "Apprentice"),
            # ("substitute", "Substitute"),
            # ("casual", "Casual"),
            # ("temporary", "Temporary"),
            ("terminate", "Terminate"),
            ("resign", "Resign"),
            ("recontract", "Recontract"),
        ],
        default="probation",
        string="Job Status",
    )
    food_bill_ded = fields.Selection([
        ('reguler', 'Reguler'),
        ('irregular', 'Irregular'),
        ('not_applicable', 'Not Applicable')
    ], string="Food Bill Policy", tracking=True)
    irregular_food_days = fields.Integer(string="Irregular Food Days", default=0)
    is_permanent = fields.Boolean(string="Is Permadnent")
    auto_permanent = fields.Boolean(string="Auto Permanent", default=False)
    is_bank = fields.Boolean(string="Pay from Bank", default=False)
    leave_allocation = fields.Char(string="Allocation Days")
    bank = fields.Many2one('res.bank', string="Bank")
    bank_branch = fields.Many2one('res.bank.branch', string='Bank Branch Name')
    # leave_id = fields.Many2one(string="Leave Type", comodel_name="hr.leave.type")
    probation_period = fields.Selection(
        string="Probation Period",
        selection=[
            ("0", "0"),
            ("1", "1"),
            ("2", "2"),
            ("3", "3"),
            ("4", "4"),
            ("5", "5"),
            ("6", "6"),
            ("7", "7"),
            ("8", "8"),
            ("9", "9"),
            ("10", "10"),
            ("11", "11"),
            ("12", "12"),
            ("13", "13"),
            ("14", "14"),
            ("15", "15"),
            ("16", "16"),
            ("17", "17"),
            ("18", "18"),
            ("19", "19"),
            ("20", "20"),
        ],
        default="3",
    )

    cron_id = fields.Many2one(
        string="Cron ID", comodel_name="ir.cron", ondelete="cascade", default=None
    )
    contract_permanent_date = fields.Date(string="Start", store=True)
    resource_calendar_id = fields.Many2one(
        related="employee_id.resource_calendar_id", readonly=False
    )
    designation = fields.Char(string="Designation", related="employee_id.job_title")
    branch_name = fields.Char(string="Branch Name P.")
    insurance_id = fields.Char(string="Insurance Id")

    probation_period_time = fields.Selection([
        ('3', '3 Months'),
        ('4', '4 Months'),
        ('5', '5 Months'),
        ('6', '6 Months'),
        ('7', '7 Months'),
        ('8', '8 Months'),
        ('9', '9 Months'),
        ('10', '10 Months'),
        ('11', '11 Months'),
        ('12', '12 Months'),
    ],
        string="Probation Period", default="3", help="Employee Probation Period time"
    )
    permanent_date_after_time = fields.Date(string='Permanent Date',
                                            compute="_compute_permanent_date_after",
                                            store=True)

    @api.depends('job_status', 'date_start', 'probation_period_time')
    def _compute_permanent_date_after(self):
        for rec in self:
            if rec.job_status != 'probation':
                rec.permanent_date_after_time = rec.date_start if rec.date_start else False
            else:
                if rec.probation_period_time:
                    rec.permanent_date_after_time = rec.date_start + relativedelta(
                        months=int(rec.probation_period_time)) if rec.date_start else False
                else:
                    raise ValueError(
                        _('Either Probation Period time is not set or Invalid value for permanent date calculation !'))

    @api.onchange("probation_period_time", "employee_id", "date_start", "job_status")
    def _onchange_job_status(self):
        for rec in self:
            if rec.job_status:
                if rec.job_status in ["terminate", "resign"]:
                    raise UserError(
                        "Please issue contract changes from Modification Window"
                    )
                else:
                    rec.employee_id.job_status = rec.job_status

                if rec.employee_id:
                    rec.name = (
                            "C-RF-" + "" + (rec.job_status) + "/" + rec.employee_id.name
                    )

            if rec.probation_period and rec.date_start:
                rec.contract_permanent_date = rec.date_start + relativedelta(
                    months=int(rec.probation_period)
                )
                rec.leave_allocation = 12 - rec.contract_permanent_date.month + 1

            if rec.job_status == "permanent":
                rec.is_permanent = True
            elif rec.job_status == "probation":
                rec.is_permanent = False
            elif rec.job_status == "recontract":
                rec.is_permanent = True

    # TODO: check odooV15 hr.contract model and add related fields if needed
    @api.onchange("employee_id", "resource_calendar_id")
    def _onchange_employee_id(self):
        if self.employee_id:
            self.job_id = self.employee_id.job_id
            self.department_id = self.employee_id.department_id
            self.date_start = self.employee_id.first_contract_date
            self.designation = self.employee_id.job_title

    @api.model_create_multi
    def create(self, vals_list):
        # Set default wage if missing
        for vals in vals_list:
            if 'wage' not in vals:
                vals['wage'] = 0.0

        # Create the contracts
        res = super(HrContract, self).create(vals_list)

        # Post-creation logic
        for contract, vals in zip(res, vals_list):
            if vals.get("resource_calendar_id"):
                contract.employee_id.resource_calendar_id = contract.resource_calendar_id

            if contract.employee_id:
                contract.job_id = contract.employee_id.job_id
                contract.designation = contract.employee_id.job_title
                if contract.bank:
                    contract.employee_id.bank_name = contract.bank.name
                # If you want to include branch name also, uncomment below
                # if contract.bank_branch_name:
                #     contract.employee_id.bank_branch_name = contract.bank_branch_name.name

        return res
    # cron code action
    def update_contracts_make_permanent(self):
        print("Cron Update Contracts (Employee Contract Permanent) Started...")
        recs = self.search([("job_status", "=", "probation")])

        for rec in recs:
            if (
                    rec.contract_permanent_date
                    and (datetime.now().date() + timedelta(days=7))
                    == rec.contract_permanent_date
            ):
                mail_template = self.env.ref("misl_employee.notify_mail_job_permanent")
                if mail_template:
                    mail_template.send_mail(rec.id, force_send=True)
                    print("Mail send to HR Responsible: ", rec.hr_responsible_id.email)

            if (
                    rec.auto_permanent
                    and rec.contract_permanent_date
                    and datetime.now().date() >= rec.contract_permanent_date
            ):
                rec.write(
                    {
                        "job_status": "permanent",
                        "is_permanent": True,
                    }
                )
                rec.sudo().employee_id.write({"job_status": "permanent"})

        print("Cron Update Contracts (Employee Contract Permanent) Job Completed.")

    # noinspection DuplicatedCode
    # @api.model_create_multi
    # def create(self, vals_list):
    #     res = super(HrContract, self).create(vals_list)
    #     for contract, vals in zip(res, vals_list):
    #         if vals.get("resource_calendar_id"):
    #             contract.employee_id.resource_calendar_id = contract.resource_calendar_id
    #
    #         if contract.employee_id:
    #             contract.job_id = contract.employee_id.job_id
    #             contract.designation = contract.employee_id.job_title
    #             contract.employee_id.bank_name = contract.bank.name
    #             # If you want to include branch name also, uncomment below
    #             # contract.employee_id.bank_branch_name = contract.bank_branch_name.name
    #     return res

    def write(self, values):
        res = super(HrContract, self).write(values)
        for contract in self:
            # Update bank_name in employee if bank is updated
            if values.get('bank') and contract.employee_id:
                if contract.bank:  # Check if bank record exists
                    contract.employee_id.bank_name = contract.bank.name
                else:
                    contract.employee_id.bank_name = False  # Clear if bank is removed

            # Update bank_branch_name in employee if bank_branch is updated
            if values.get('bank_branch') and contract.employee_id:  # Changed from 'bank_branch_name' to 'bank_branch'
                if contract.bank_branch:  # Check if bank_branch record exists
                    contract.employee_id.bank_branch_name = contract.bank_branch.name
                else:
                    contract.employee_id.bank_branch_name = False

            # Update job_status in employee
            if values.get('job_status') and contract.employee_id:
                contract.employee_id.job_status = contract.job_status

            # Update resource_calendar_id in employee
            if values.get('resource_calendar_id') and contract.employee_id:
                contract.employee_id.resource_calendar_id = contract.resource_calendar_id.id
        return res

    @api.depends("state", "company_id")
    def update_company(self):
        for rec in self:
            if rec.state == "open":
                rec.employee_id.write({"company_id": rec.company_id.id})
