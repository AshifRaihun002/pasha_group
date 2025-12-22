# -*- coding: utf-8 -*-

import logging

from odoo import api, fields, models, _
from odoo.osv.expression import AND
import datetime
from datetime import date
from datetime import datetime, time, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import UserError, ValidationError



_logger = logging.getLogger(__name__)


class HrEmployee(models.Model):
    _inherit = "hr.employee"
    _parent_name = "parent_id"  # by default its name is parent_id you can change it
    # _parent_store = (
    #     True  # tell odoo that this model support parent & child relation ship
    # )

    def _get_default_resource(self):
        rc = self.env['resource.calendar'].sudo().search([('company_id', '=', self.env.company.id)], limit=1)
        if rc:
            return rc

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
    has_timesheet = fields.Boolean(
        compute='_compute_has_timesheet',
        groups="hr.group_hr_user,base.group_system,base.group_user",
        export_string_translation=False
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
    resource_calendar_id = fields.Many2one(string="Working Shift", help="Running Shift", default=_get_default_resource,
        domain="[('company_id', '=', company_id)]")
    double_shift_active = fields.Boolean(string="Double Shift Active", default=False)

    has_work_entries = fields.Boolean(
        compute='_compute_has_work_entries',
        store=True,  # Keep it as computed, without storing
        groups="base.group_system,hr.group_hr_user,base.group_user"
    )
    calendar_mismatch = fields.Boolean(related='contract_id.calendar_mismatch',
                                       groups="base.group_system,hr.group_hr_user,base.group_user")

    # activity_ids = fields.One2many(groups="hr.group_hr_user,misl_employee.group_hr_employee ")

    all_subordinate_ids = fields.Many2many(
        'hr.employee', compute='_compute_all_subordinates', store=False
    )

    emp_join_date = fields.Date(string=" Employee Joining Date")

    activity_ids = fields.One2many(groups="", compute_sudo=True)
    activity_exception_decoration = fields.Char(groups="", compute_sudo=True)
    activity_exception_icon = fields.Char(groups="", compute_sudo=True)
    activity_state = fields.Selection(groups="", compute_sudo=True)
    activity_summary = fields.Char(groups="", compute_sudo=True)
    activity_type_icon = fields.Char(groups="", compute_sudo=True)
    activity_type_id = fields.Many2one(groups="", compute_sudo=True)
    birthday = fields.Date(groups="", compute_sudo=True)
    hourly_cost = fields.Monetary(compute='_calculate_hourly_rate', groups="hr.group_hr_user,misl_employee.contract_wages_admin")


    def _compute_all_subordinates(self):
        for employee in self:
            subordinates = self._get_all_subordinates(employee)
            employee.all_subordinate_ids = [(6, 0, subordinates.ids)]

    def _get_all_subordinates(self, employee):
        """Recursively get all subordinates of an employee"""
        all_subs = self.env['hr.employee'].search([('parent_id', '=', employee.id)])
        for sub in all_subs:
            all_subs |= self._get_all_subordinates(sub)  # Recursive call
        return all_subs


    def _compute_has_work_entries(self):
        """Compute whether an employee has work entries"""
        if not self:
            return

        # Fetch employees' work entry existence from the database
        query = """
                SELECT e.id, EXISTS(SELECT 1 FROM hr_work_entry WHERE employee_id = e.id LIMIT 1)
                FROM hr_employee e
                WHERE e.id = ANY(%s)
            """
        self.env.cr.execute(query, (list(self.ids),))
        result = dict(self.env.cr.fetchall())

        # Assign values to employees
        for employee in self:
            employee.has_work_entries = result.get(employee.id, False)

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

    age = fields.Integer(string="Age", compute='_compute_age', groups="hr.group_hr_user")
    # 2️⃣  Read-friendly text
    tenure_pretty = fields.Char(
        string="Service Period",
        compute="_compute_tenure_pretty",
        store=False,
        groups="hr.group_hr_user",
    )

    @api.depends('birthday')
    def _compute_age(self):
        for item in self:
            if item.birthday:
                today = date.today()
                age = today.year - item.birthday.year - (
                        (today.month, today.day) < (item.birthday.month, item.birthday.day))
                item.age = age
            else:
                item.age = 0

    @api.depends('emp_join_date')
    def _compute_tenure_float(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.emp_join_date:
                diff = relativedelta(today, rec.emp_join_date)
                total_months = diff.years * 12 + diff.months
                rec.tenure = round(total_months / 12, 2)
            else:
                rec.tenure = 0.0

    @api.depends('emp_join_date')
    def _compute_tenure_pretty(self):
        today = fields.Date.context_today(self)
        for rec in self:
            if rec.emp_join_date:
                diff = relativedelta(today, rec.emp_join_date)
                years, months, days = diff.years, diff.months, diff.days
                parts = []
                if years:
                    parts.append(_("%s Year%s") % (years, 's' if years != 1 else ''))
                if months:
                    parts.append(_("%s Month%s") % (months, 's' if months != 1 else ''))
                if days or not parts:  # always show something
                    parts.append(_("%s Day%s") % (days, 's' if days != 1 else ''))
                rec.tenure_pretty = ' '.join(parts)
            else:
                rec.tenure_pretty = _("1 Day")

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

    # @api.model
    # def create(self, vals):
    #     if not vals.get("emp_id"):
    #         vals["emp_id"] = (
    #             self.sudo().env["ir.sequence"].next_by_code("employee.sequence")
    #         )
    #     return super(HrEmployee, self).create(vals)

    @api.model
    def create(self, vals_list):
        if isinstance(vals_list, dict):
            vals_list = [vals_list]
        for vals in vals_list:
            if not vals.get('emp_id'):
                # Get company
                company = self.env['res.company'].browse(vals.get('company_id')) if vals.get(
                    'company_id') else self.env.company
                if not company.prefix:
                    raise ValidationError(_("The Company prefix is not set"))

                prefix = company.prefix

                # Parse join date
                join_date_str = vals.get('emp_join_date')
                if not join_date_str:
                    raise ValidationError(_("Employee Joining Date must be given"))

                join_date = fields.Datetime.from_string(join_date_str)
                year = join_date.year % 100  # Last 2 digits

                # Sequence code
                sequence_code = "employee.sequence"

                # Search for sequence
                sequence = self.env['ir.sequence'].search([
                    ('code', '=', sequence_code),
                    ('company_id', '=', company.id)
                ], limit=1)

                if not sequence:
                    # Create sequence range for the year
                    self.env['ir.sequence.date_range'].sudo().create({
                        'sequence_id': sequence.id,
                        'date_from': date(day=1, month=1, year=join_date.year),
                        'date_to': date(day=31, month=12, year=join_date.year),
                        'number_next_actual': 1
                    })
                    sequence_id = self.env['ir.sequence'].sudo().next_by_code(sequence_code,
                                                                              sequence_date=join_date.date())
                else:
                    sequence_id = sequence.sudo().next_by_id(sequence_date=join_date.date())

                # Compose final employee ID
                emp_id_value = f"{prefix}{year:02d}{sequence_id}"
                vals['emp_id'] = emp_id_value
                vals['device_id'] = emp_id_value

        return super(HrEmployee, self).create(vals_list)


    def assign_leave_manager(self):
            for rec in self.search([('active', '=', True)]):
                if rec.parent_id and rec.parent_id.user_id:
                    rec.write({'leave_manager_id': rec.parent_id.user_id.id})

    @api.depends('contract_id.wage', 'contract_id.state', 'employee_type', 'resource_calendar_id.hours_per_day')
    def _calculate_hourly_rate(self):
        for rec in self:
            # Check if contract is open and employee type is either employee or worker
            if rec.contract_id and rec.contract_id.state == 'open' and rec.employee_type in ['employee', 'worker']:
                # Calculate hourly cost: (wage/30) ÷ hours_per_day
                rec.hourly_cost = (rec.contract_id.wage / 30) / rec.resource_calendar_id.hours_per_day if rec.resource_calendar_id.hours_per_day else 0
            else:
                rec.hourly_cost = 0


class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model
    def create(self, vals):
        company = super().create(vals)

        # Get the current year (last 2 digits)
        # year = datetime.now().year % 100
        self.create_sequence(company)

        self._copy_salary_rules_to_company(company)

        return company

    def create_sequence(self, company):
        sequence_code = "employee.sequence"
        # Check if the sequence already exists
        existing_sequence = self.env['ir.sequence'].search([
            ('code', '=', sequence_code),
            ('company_id', '=', company.id),
        ], limit=1)
        if not existing_sequence:
            # Clone from base sequence if available, or create new directly
            base_sequence = self.sudo().env.ref('misl_employee.employee_sequence', raise_if_not_found=False)
            new_sequence = base_sequence.copy()
            new_sequence.write(
                {
                    'company_id': company.id,
                    'use_date_range': True
                }
            )
            new_sequence.date_range_ids = [
                (0, 0, {'date_from': date(day=1, month=1, year=fields.Date.today().year),
                    'date_to': date(day=31, month=12,year=fields.Date.today().year),
                    'number_next_actual': 1})
            ]

    def _copy_salary_rules_to_company(self, company):
        # All salary rule XML IDs from your data file
        rule_ids = [
            "pf_rule", "food_bill_rule", "house_rent_rule", "basic_sal_rule",
            "gross_sal_rule", "medical_allowance_rule", "conveyance_allowance_rule",
            "entertainments_allowance_rule", "other_allowance_rule", "total_earning_rule",
            "loan_rule", "total_deduction_rule", "hr_vat_deduction_rule", "mobile_bill_rule",
            "bonus_rule", "net_salary_rule", "tax_rule", "disciplinary_rule",
            "late_check_in_rule", "early_check_out_rule", "absent_rule",
            "salary_advance_rule", "overtime_rule"
        ]

        input_ids = [
            "mobile_bill_input", "bonus_input", "tax_rule_input", "disciplinary_rule_input"
        ]

        module = 'misl_payroll'  # 🔁 Replace this with your actual module name

        for rule_id in rule_ids:
            try:
                template = self.env.ref(f'{module}.{rule_id}', raise_if_not_found=True).sudo().with_company(company.id)
                template.copy(default={'company_id': company.id})
                _logger.info(f"✔ Copied salary rule {rule_id} for company {company.name}")
            except ValueError:
                _logger.warning(f"⚠ Could not find rule {rule_id} in module {module}")

        for input_id in input_ids:
            try:
                template = self.env.ref(f'{module}.{input_id}', raise_if_not_found=True)
                template.copy()
                _logger.info(f"✔ Copied rule input {input_id}")
            except ValueError:
                _logger.warning(f"⚠ Could not find rule input {input_id} in module {module}")
