# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.tools.translate import _

from odoo.exceptions import UserError, ValidationError


class EmployeeClearance(models.Model):
    _name = "employee.contract.clearance"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Employee Clearance"
    _order = "id desc"

    name = fields.Char(
        string="Name",
        copy=False,
        default=lambda self: self.env["ir.sequence"].next_by_code(
            "employee.contract.clearance"
        ),
    )
    employee_id = fields.Many2one("hr.employee", string="Employee", store=True)
    emp_contract = fields.Many2one(
        "hr.contract",
        related="employee_id.contract_id",
        string="Employee",
        domain=[("employee_id", "=", "employee_id"), ("state", "=", "open")],
        store=True,
    )
    department_id = fields.Many2one(
        "hr.department",
        related="employee_id.department_id",
        readonly=True,
        string="Department",
    )
    company_id = fields.Many2one(
        "res.company", string="Company", related="employee_id.company_id"
    )
    job_position = fields.Many2one(
        "hr.job", related="employee_id.job_id", readonly=True, string="Job Position"
    )
    emp_id = fields.Char(related="employee_id.emp_id", string="Employee Id", store=True)
    old_empid = fields.Char(related="employee_id.old_empid", string="Old Id")
    date = fields.Date(string="Date", default=fields.Date.today(), readonly=True)

    # section_id = fields.Char( string='Section Name',required=True)
    # _id = fields.Many2one('stock.warehouse', string='Branch')
    # work_section = fields.Many2one(string='Section', comodel_name='stock.location')
    # counter = fields.Char(string="Counter")
    # status = fields.Char(compute='status_compute', string='Status')

    # state = fields.Selection(
    #     [
    #         ("draft", "Draft"),
    #         ("confirm", "Submitted"),
    #         ("hr", "HR Clearance"),
    #         ("it", "IT Clearance"),
    #         ("approve", "Accounts Clearance"),
    #         ("cancel", "Canceled"),
    #     ],
    #     string="State",
    #     default="draft",
    #     tracking=True,
    #     copy=False,
    # )

    date_requested = fields.Datetime(
        string="Creation Date", default=fields.Datetime.now
    )
    note = fields.Html(string="Note")

    # ========== DYNAMIC APPROVAL ===========

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "On-Process"),
            ("done", "Done"),
            ("cancel", "Canceled"),
        ],
        string="Status",
        copy=False,
        default="draft",
        readonly=True,
        required=True,
        tracking=True,
    )

    approval_config_id = fields.Many2one(
        'approval.config', string='Approval Type', domain="[('approval_type', '=', 'settlement')]"
    )
    stage_id = fields.Many2one(
        "approval.line", "Approval Stage", copy=False, tracking=True,group_expand="_read_group_stage_ids",
        domain="[('config_id', '=', approval_config_id), ('config_id', '!=', False)]"
    )

    # stage_id = fields.Many2one(
    #     "approval.config",
    #     "Approval Stage",
    #     copy=False,
    #     tracking=True,
    #     group_expand="_read_group_stage_ids",
    #     default=lambda self: self.env["approval.config"].search(
    #         [("approval_type", "=", "settlement")],
    #         order="sequence asc",
    #         limit=1,
    #     ),
    # )

    # is_final = fields.Boolean(string="Final", )
    # next_stage_id = fields.Many2one(
    #     related="stage_id.next_stage_id", string="Next Stage"
    # )
    # user_can_approve = fields.Boolean(related="stage_id.user_can_approve")

    @api.model
    def _read_group_stage_ids(self, stages, domain, order):
        return self.env["approval.config"].search([], order=order)

    def confirm(self):
        for records in self:
            records.sudo().write({"state": "confirmed"})

    def approve(self):
        for records in self:

            approval_config = records.approval_config_id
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
            if not has_next_stage:
                records.sudo().write(
                    {
                        "state": "confirmed",
                        "stage_id": next_stage.id,
                    }
                )
            else:
                records.sudo().write(
                    {"state": "done", "stage_id": next_stage.id}
                )

    def action_cancel(self):
        for rec in self:
            rec.sudo().write({"state": "cancel"})

    # ================= DYNAMIC APPROVE END =====================

    def mail_sender(self, message, receipant_ids):
        self.message_post(body=_(str(message)), partner_ids=receipant_ids)

    # TODO: payroll dependency, grep payslipscount
    # payslipscount = fields.Integer(
    #     string="Payslip Count", compute="_compute_employee_payslips_ids"
    # )

    # TODO: payroll dependency
    # def _compute_employee_payslips_ids(self):
    #     for rec in self:
    #         rec.payslipscount = self.env["hr.payslip"].search_count(
    #             [("employee_id", "=", rec.employee_id.id)]
    #         )

    # def action_current_payslipscount(self):
    #     return {
    #         "name": "Payslip",
    #         "type": "ir.actions.act_window",
    #         "res_model": "hr.payslip",
    #         "view_type": "form",
    #         "view_mode": "list,form",
    #         "res_id": False,
    #         "context": False,
    #         "target": "current",
    #         "domain": [("employee_id", "=", self.employee_id.id)],
    #     }
    #
    punishmentcount = fields.Integer(compute="_compute_employee_punishmentcount")

    def _compute_employee_punishmentcount(self):
        for rec in self:
            rec.punishmentcount = self.env["misl.punishments"].search_count(
                [
                    ("employee_id", "=", rec.employee_id.id),
                    ("type_of", "=", "financial"),
                    ("state", "!=", "draft"),
                ]
            )

    def act_current_punishment(self):
        return {
            "name": "Disciplinary Actions",
            "type": "ir.actions.act_window",
            "res_model": "misl.punishments",
            "view_type": "form",
            "view_mode": "list,form",
            "res_id": False,
            "context": False,
            "target": "current",
            "domain": [
                ("employee_id", "=", self.employee_id.id),
                ("type_of", "=", "financial"),
                ("state", "!=", "draft"),
            ],
        }

    requisitionscount = fields.Integer(compute="_compute_employee_requisitionscount")

    def _compute_employee_requisitionscount(self):
        for rec in self:
            rec.requisitionscount = self.env["requisition.master"].search_count(
                [("employee_id", "=", rec.employee_id.id), ("state", "!=", "draft")]
            )

    def act_current_requisitions(self):
        return {
            "name": "Requisitions",
            "type": "ir.actions.act_window",
            "res_model": "requisition.master",
            "view_type": "form",
            "view_mode": "list,form",
            "res_id": False,
            "context": False,
            "target": "current",
            "domain": [
                ("employee_id", "=", self.employee_id.id),
                ("state", "!=", "draft"),
            ],
        }

    # advance_count = fields.Integer(compute="_compute_employee_advancecount")

    # TODO: salary advance
    # def _compute_employee_advancecount(self):
    #     for rec in self:
    #         rec.advance_count = self.env["salary.advance"].search_count(
    #             [("employee_id", "=", rec.employee_id.id), ("state", "!=", "draft")]
    #         )
    #
    # def act_current_advance_count(self):
    #     return {
    #         "name": "Paylsip Advances",
    #         "type": "ir.actions.act_window",
    #         "res_model": "salary.advance",
    #         "view_type": "form",
    #         "view_mode": "list",
    #         "res_id": False,
    #         "context": False,
    #         "target": "current",
    #         "domain": [("employee_id", "=", self.employee_id.id)],
    #     }

    def _default_employee(self):
        return self.env["hr.employee"].search([("user_id", "=", self.env.uid)], limit=1)

    # TODO: extends loan module
    # def unlink(self):
    #     for loan in self:
    #         if loan.state not in ('draft'):
    #             raise UserError(
    #                 'You cannot delete a settelment which is confirmed')
    #     return super(EmployeeClearance, self).unlink()
