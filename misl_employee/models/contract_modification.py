# -*- coding: utf-8 -*-
from datetime import datetime

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError


class MislHrContract(models.Model):
    _name = "misl.hr.contracts"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = "Employee Contract"
    _order = "id desc"

    name = fields.Char(
        string="Name",
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code("misl.hr.contracts"),
    )
    date_requested = fields.Datetime(
        string="Date Requested", default=fields.Datetime.now, readonly=True
    )
    employee_id = fields.Many2one("hr.employee", store=True)
    emp_id = fields.Char(related="employee_id.emp_id", string="Employee ID", store=True)
    old_empid = fields.Char(related="employee_id.old_empid", string="Old ID")
    company_id = fields.Many2one(
        "res.company", "Company", related="employee_id.company_id", store=True
    )
    department_id = fields.Many2one(
        "hr.department", "Department", related="employee_id.department_id", store=True
    )
    # _id = fields.Many2one('stock.warehouse', string='Branch')
    # work_section = fields.Many2one(string='Section', comodel_name='stock.location')
    # counter = fields.Char(string="Counter")
    emp_contract = fields.Many2one(
        "hr.contract",
        string="Contract",
        default=lambda self: self.env["hr.contract"]
        .sudo()
        .search([("employee_id", "=", self.employee_id.id), ("state", "=", "open")])
        .id,
        domain=[("employee_id", "=", "employee_id"), ("state", "=", "open")],
        store=True,
    )
    # current_amount = fields.Monetary(related="employee_id.contract_id.wage",
    #                                   string='Current Salary')
    current_amount = fields.Float(string="Current Salary")
    change_amount = fields.Float(string="Change", required=True)

    updated_amount = fields.Float(
        string="Updated Salary", compute="compute_updated_amount", readonly=True
    )

    operation_type = fields.Selection(
        [
            ("amount_change", "Amount"),
            ("actions_resign", "Resign"),
            ("actions_terminate", "Terminate"),
        ],
        string="Operation Type",
    )

    type_of = fields.Selection(
        [
            ("increment", "Increment"),
            ("decrement", "Decrement"),
        ],
        string="Type",
        default="increment",
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submit", "Submitted"),
            ("closed", "Closed"),
        ],
        string="State",
        default="draft",
        tracking=True,
        copy=False,
    )


    job_position = fields.Many2one(
        "hr.job", related="employee_id.job_id", readonly=True, string="Current Position"
    )
    to_job_position = fields.Many2one(
        "hr.job", readonly=True, string="Revised Position")
    note = fields.Char(string="Note")

    cron_id = fields.Many2one(
        string="Automation", comodel_name="ir.cron", ondelete="cascade", default=None
    )


    @api.onchange("employee_id")
    def _compute_field_employee_id(self):
        for record in self:
            if record.employee_id:
                record.current_amount = record.employee_id.contract_id.wage
                # record._id  = record.employee_id.wh_location_id
                # record.work_section =  record.employee_id.work_section
                # record.emp_id =  record.employee_id.emp_id
                # record.old_empid =  record.employee_id.old_empid
                # record.counter =  record.employee_id.counter

    @api.onchange("change_amount")
    def compute_updated_amount(self):
        for rec in self:
            if rec.operation_type == "amount_change":
                if rec.type_of == "increment" and rec.change_amount <= 0:
                    rec.change_amount = 0
                    raise ValidationError(_("Invalid Change Value for Type Increment"))
                elif rec.type_of == "decrement" and rec.change_amount >= 0:
                    raise ValidationError(_("Invalid Change Value for Type Decrement"))

            if (rec.change_amount) + (rec.current_amount) < 0:
                raise ValidationError(_("Invalid Change Value"))
            rec.updated_amount = (
                (rec.change_amount + rec.current_amount) if rec.change_amount else 0
            )

    # def unlink(self):
    #     state_description_values = {
    #         elem[0]: elem[1]
    #         for elem in self._fields["state"]._description_selection(self.env)
    #     }
    #     for line in self.filtered(lambda transfer: transfer.state not in ["draft"]):
    #         raise UserError(
    #             _('You cannot delete "Modification" which is in "%s" state.')
    #             % (state_description_values.get(line.state),)
    #         )
    #     return super(MislHrContract, self).unlink()

    from_time = fields.Datetime(string="Start", required=True)
    to_time = fields.Datetime(
        string="End",
    )

    @api.constrains("from_time", "to_time")
    def _check_validity_check_in_check_out(self):
        for rec in self:
            if rec.from_time and rec.to_time and rec.to_time < rec.from_time:
                raise ValidationError(
                    _('"To" time cannot be earlier than "From" time.')
                )

    # cron code action
    def update_contracts(self):
        print('Cron "Employee Contract Modification" Started...')
        recs = self.search([("state", "=", "submit")])
        for rec in recs:
            rec.emp_contract = (
                self.env["hr.contract"]
                .sudo()
                .search(
                    [("employee_id", "=", rec.employee_id.id), ("state", "=", "open")]
                )
                .id
            )
            falls_in_current = (rec.from_time.date() - datetime.now().date()).days < 1
            prev_recs_and_resign = (rec.from_time.date() < datetime.now().date()) and (
                rec.operation_type in ["actions_resign", "actions_terminate"]
            )

            if falls_in_current or prev_recs_and_resign:
                print("Upgrading Contract")
                print(rec.id)
                print(rec.operation_type)
                if rec.operation_type == "amount_change":
                    new_contract_vals = {}
                    rec.emp_contract.write(
                        {
                            # "date_start": rec.from_time.date(),
                            "date_end": rec.to_time.date() if rec.to_time else False,
                            "wage": rec.updated_amount,
                            "job_id": rec.to_job_position.id,
                        }
                    )
                    rec.employee_id.job_id = rec.to_job_position.id
                    rec.state = "closed"
                elif rec.operation_type == "actions_resign":
                    rec.emp_contract.write(
                        {
                            # "state": "cancel",
                            "job_status": "resign",
                            "date_end": rec.from_time.date(),
                        }
                    )
                    rec.employee_id.job_status = "resign"
                    # rec.employee_id.active = False
                    rec.state = "closed"
                elif rec.operation_type == "actions_terminate":
                    rec.emp_contract.write(
                        {
                            # "state": "cancel",
                            "job_status": "terminate",
                            "date_end": rec.from_time.date(),
                        }
                    )
                    rec.employee_id.job_status = "terminate"
                    # rec.employee_id.active = False
                    rec.state = "closed"
        print('Cron "Employee Contract Modification" Completed.')

    def action_submit(self):
        for rec in self:
            if rec.operation_type == "amount_change" and rec.updated_amount <= 0:
                raise ValidationError(_("Invalid Change Value"))

            if not rec.to_job_position:
                rec.to_job_position = rec.job_position
            rec.state = "submit"
