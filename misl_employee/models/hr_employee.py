# -*- coding: utf-8 -*-

import logging

from odoo import api, fields, models
from odoo.osv.expression import AND
import datetime
from datetime import date

_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = "hr.employee"
    _parent_name = "parent_id"  # by default its name is parent_id you can change it
    # _parent_store = (
    #     True  # tell odoo that this model support parent & child relation ship
    # )

    emp_id = fields.Char(string="Employee ID", store=True)
    old_empid = fields.Char(string="Employee Old ID")
    device_id = fields.Char(string="Device ID")

    # TODO: add bank details to res.partner model then remove the following:
    # bank_name = fields.Char(
    #     string="Bank Name", related="contract_id.bank_name", store=True
    # )
    # bank_branch_name = fields.Char(
    #     string="Branch Name", related="contract_id.branch_name", store=True
    # )
    bank_name = fields.Char(
        string="Bank Name", store=True
    )
    bank_branch_name = fields.Char(
        string="Branch Name", store=True
    )







    insurance_id = fields.Char(
        string="Insurance ID", related="contract_id.insurance_id", store=True
    )
    account_no = fields.Char(
        string="Bank Account", store=True, related="contract_id.account_no"
    )

    first_contract_date = fields.Date(
        compute="_compute_first_contract_date",
        string="Joining Date",
        groups="base.group_user",
        store=True,
    )
    contract_warning = fields.Boolean(
        string="Contract Warning",
        store=True,
        compute="_compute_contract_warning",
        groups="base.group_user",
    )
    barcode = fields.Char(
        string="Badge ID",
        help="ID used for employee identification.",
        groups="base.group_user",
        copy=False,
    )
    job_id = fields.Many2one(
        "hr.job",
        "Designation",
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
    )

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
    # personal_phone = fields.Char()
    country_of_birth = fields.Many2one(default=19, groups="hr.group_hr_user", tracking=True)
    # joining_date = fields.Date(string='Joining Date')

    father_name = fields.Char(string="Father's Name")
    mother_name = fields.Char(string="Mother's Name")
    height = fields.Char(string="Height")
    identify_symbol = fields.Char(string="Identify Symbol")
    religion = fields.Selection(
        [
            ("islam", "Islam"),
            ("hindu", "Hindu"),
            ("christian", "Christian"),
            ("others", "Others"),
        ],
        string="Religion",
        default="islam",
    )

    # nid = fields.Char(string="N.ID/B.ID")
    emergency_realtionship = fields.Char(string="Relation")
    emergency_address = fields.Char(string="Address")
    permanent_address = fields.Char(string="Permanent Address")

    group = fields.Many2one("misl.bloodgroup", string="Blood Group")
    reference = fields.One2many(
        "misl.reference",
        "employee_id",
        string="Employee Reference",
    )
    education = fields.One2many(
        "misl.education",
        "employee_id",
        string="Qualifications",
    )
    work_experience = fields.One2many(
        "misl.work.experience",
        "employee_id",
        string="Experiences",
        readonly=False,
    )
    training = fields.One2many(
        "misl.training",
        "employee_id",
        string="Trainings",
    )

    nominee = fields.One2many(
        "misl.employee.nominee",
        "employee_id",
        string="Nominees",
    )
    punishments = fields.One2many(
        "misl.punishments",
        "employee_id",
        string="Punishments",
    )
    punishemnts_ids = fields.One2many(
        comodel_name="misl.punishments",
        inverse_name="employee_id",
        string="Punishments IDs",
    )

    dual_country_id = fields.Many2one(
        "res.country",
        "Dual Nationality (Country)",
        groups="hr.group_hr_user",
        tracking=True,
    )
    dual_nid = fields.Char(
        string="Dual NID No", groups="hr.group_hr_user", tracking=True
    )
    job_description = fields.Text("Job Description")

    allowed_emp_ids = fields.Binary(
        compute="_compute_allowed_emp_ids",
        string="Allowed Employees",
        readonly=True,
    )
    state_id = fields.Many2one(
        "res.country.state", string="District", domain=[("country_id.code", "=", "BD")]
    )
    section_id = fields.Many2one("hr.section", string="Section")
    is_supervisor = fields.Boolean(
        compute="_compute_is_supervisor", string="Is a Supervisor", store=True
    )
    hide_view = fields.Boolean(compute="_compute_hide_view")
    tin = fields.Char(string="TIN")

    # shift
    resource_calendar_id = fields.Many2one(string="Working Shift", help="Running Shift")
    double_shift_active = fields.Boolean(string="Double Shift Active", default=False)

    def compute_age(self):
        for item in self:
            if item.birthday:
                today = date.today()
                age = today.year - item.birthday.year - ((today.month, today.day) < (item.birthday.month, item.birthday.day))
                item.age = age
            else:
                item.age = 0

    def compute_tenure(self):
        for item in self:
            if item.first_contract_date:
                today = date.today()
                tenure = today.year - item.first_contract_date.year - ((today.month, today.day) < (item.first_contract_date.month, item.first_contract_date.day))
                item.tenure = tenure
            else:
                item.tenure = 0

    age = fields.Integer(string="Age", compute=compute_age, groups="hr.group_hr_user")
    tenure = fields.Integer(string="Service Period", compute=compute_tenure, groups="hr.group_hr_user")

    def update_designation(self):
        all = self.search([('job_id', '=', False)])
        for item in all:
            if item.contract_id.job_id:
                item.job_id = item.contract_id.job_id


    @api.depends("user_id")
    def _compute_hide_view(self):
        for rec in self:
            f = (
                self.env.user.has_group("base.group_system")
                or self.env.user.has_group("base.group_erp_manager")
                or self.env.user.has_group("hr.group_hr_manager")
                or self.env.user.has_group("base.erp_manager")
                or (rec.user_id and rec.user_id.id == self.env.uid)
                or (
                    self.env.user.employee_id
                    and rec.id in self.env.user.employee_id.allowed_emp_ids
                )
                or (
                    rec.department_id
                    and rec.department_id.manager_id
                    and rec.department_id.manager_id.user_id
                    and rec.department_id.manager_id.user_id.id == self.env.uid
                )
            ) or False
            rec.hide_view = not f

    @api.depends("child_ids")
    def _compute_is_supervisor(self):
        for rec in self:
            if len(rec.child_ids) > 0:
                rec.is_supervisor = True
            else:
                rec.is_supervisor = False

    def _compute_allowed_emp_ids(self):
        for rec in self:
            visited = set()
            for parent in rec.child_ids:
                self.dfs(visited, parent)
            rec.allowed_emp_ids = list(visited)

    def dfs(self, visited, parent):
        if parent.id not in visited:
            visited.add(parent.id)
            for child in parent.child_ids:
                self.dfs(visited, child)

    _sql_constraints = [
        (
            "emp_id_unique",
            "unique(emp_id)",
            "The employee id must be unique!Please Check Sequence Number in Settings",
        ),
        (
            "device_id_unique",
            "unique(device_id)",
            "The Device id must be unique!",
        ),
    ]

    def toggle_active(self):
        """Archive contract and employee at the same time"""
        for rec in self:
            if rec._origin.active:
                rec.contract_id.active = False
        return super(HrEmployee, self).toggle_active()

    @api.model
    def _name_search(
        self, name="", args=None, operator="ilike", limit=100, name_get_uid=None
    ):
        args = args or []
        domain = []
        if (name or "").strip():
            domain = ["|", (self._rec_name, operator, name), ("emp_id", operator, name)]
        return self._search(
            AND([domain, args]), limit=limit, access_rights_uid=name_get_uid
        )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("emp_id"):
                vals["emp_id"] = (
                    self.sudo().env["ir.sequence"].next_by_code("employee.sequence")
                )
        return super(HrEmployee, self).create(vals_list)

    def assign_leave_manager(self):
        for rec in self.search([('active', '=', True)]):
            if rec.parent_id and rec.parent_id.user_id:
                rec.write({'leave_manager_id': rec.parent_id.user_id.id})
