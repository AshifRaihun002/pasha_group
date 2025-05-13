# -*- coding: utf-8 -*-
from datetime import datetime, timedelta

from dateutil.relativedelta import relativedelta
from odoo import api, fields, models
from odoo.exceptions import UserError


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
    is_permanent = fields.Boolean(string="Is Permadnent")
    auto_permanent = fields.Boolean(string="Auto Permanent", default=False)
    is_bank = fields.Boolean(string="Pay from Bank", default=True)
    leave_allocation = fields.Char(string="Allocation Days")
    bank = fields.Many2one('res.bank', string="Bank")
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






    @api.onchange("probation_period", "employee_id", "date_start", "job_status")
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

        #     if not self.transfer_id:
        #         if self.employee_id.sudo()._id.calender_ids:
        #
        #             res = {
        #                 "domain": {
        #                     "resource_calendar_id": [
        #                         (
        #                             "id",
        #                             "in",
        #                             self.employee_id.sudo()._id.calender_ids.ids,
        #                         )
        #                     ]
        #                 }
        #             }
        #
        #             if len(self.employee_id._id.calender_ids) == 1:
        #                 self.resource_calendar_id = (
        #                     self.employee_id.resource_calendar_id.id
        #                 )
        #
        #             return res
        #     else:
        #         res = {"domain": {"resource_calendar_id": [("id", "in", [])]}}
        #         return res
        # else:
        # return {"domain": {"resource_calendar_id": [("id", "in", [])]}}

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
    @api.model_create_multi
    def create(self, vals_list):
        res = super(HrContract, self).create(vals_list)
        for contract, vals in zip(res, vals_list):
            if vals.get("resource_calendar_id"):
                contract.employee_id.resource_calendar_id = contract.resource_calendar_id

            if contract.employee_id:
                contract.job_id = contract.employee_id.job_id
                contract.designation = contract.employee_id.job_title
                contract.employee_id.bank_name = contract.bank.name
                # If you want to include branch name also, uncomment below
                # contract.employee_id.bank_branch_name = contract.bank_branch_name.name
        return res

    def write(self, values):
        res = super(HrContract, self).write(values)
        for contract in self:
            if values.get('bank') and contract.employee_id and contract.bank:
                contract.employee_id.bank_name = contract.bank.name
            if values.get('bank_branch_name') and contract.employee_id and contract.bank_branch_name:
                contract.employee_id.bank_branch_name = contract.bank_branch_name.name
            if values.get('job_status') and contract.employee_id:
                contract.employee_id.job_status = contract.job_status
            if values.get('resource_calendar_id') and contract.employee_id and contract.resource_calendar_id:
                contract.employee_id.resource_calendar_id = contract.resource_calendar_id.id
        return res

    @api.depends("state", "company_id")
    def update_company(self):
        for rec in self:
            if rec.state == "open":
                rec.employee_id.write({"company_id": rec.company_id.id})
