from odoo import fields, models
from odoo.exceptions import ValidationError


class LeaveReportAll(models.TransientModel):
    _name = "leave.report.all"
    _description = "Leave Report All"

    def _get_default_company(self):
        return self.env.company.id

    def _get_default_start_date(self):
        start_at, _ = (
            self.env["hr.leave"].sudo().find_range(fields.Datetime.now().date())
        )

        return start_at

    def _get_default_end_date(self):
        _, end_at = self.env["hr.leave"].sudo().find_range(fields.Datetime.now().date())

        return end_at

    company_id = fields.Many2one(
        "res.company", string="Company", default=_get_default_company
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
    )

    section_id = fields.Many2one(
        "hr.section",
        string="Section",
        domain="['|', ('company_id', '=', company_id), ('company_id', '=', False), '|', ('department_id', '=', department_id), ('department_id', '=', False)]",
    )

    designation_ids = fields.Many2many("hr.job", string="Designation")
    tag_ids = fields.Many2many("hr.employee.category", string="Tags")
    start_date = fields.Date(
        string="Start Date", default=_get_default_start_date, required=True
    )
    end_date = fields.Date(
        string="End Date", default=_get_default_end_date, required=True
    )

    rows = fields.Binary(compute="_compute_data", readonly=True)
    leave_types = fields.Binary(compute="_compute_data", readonly=True)

    date_time = fields.Datetime(default=fields.Datetime.now(), readonly=True)
    printed_by = fields.Char(default=lambda s: s.env.user.name, readonly=True)

    def _compute_data(self, domain=[]):
        if self.company_id:
            domain += [("company_id", "=", self.company_id.id)]

        if self.department_id:
            domain += [("department_id", "=", self.department_id.id)]

        if self.section_id:
            domain += [("section_id", "=", self.section_id.id)]

        if self.designation_ids:
            domain += [("job_id", "in", self.designation_ids.ids)]

        if self.tag_ids:
            domain += [("category_ids", "in", self.tag_ids.ids)]

        EmployeeObj = self.env["hr.employee"].sudo().search(domain)
        employee_ids = EmployeeObj.mapped("id")

        if not employee_ids:
            raise ValidationError("Employee not found, please change your filter")

        LeaveTypeObj = self.env["hr.leave.type"].sudo().search([('company_id', '=', self.company_id.id)])
        leave_report_data = {
            employee.id: {
                "name": employee.name,
                "emp_id": employee.emp_id,
                "leave": {
                    leave_type.name: {"used": 0, "remaining": 0}

                    for leave_type in LeaveTypeObj
                },
            }

            for employee in EmployeeObj
        }

        LeaveObj = self.env["hr.leave"].sudo()
        start_at, end_at = LeaveObj.find_range(self.start_date)
        start_at2, _ = LeaveObj.find_range(self.end_date)

        if start_at != start_at2:
            raise ValidationError(("Time range conflicts two fiscal year"))

        allocation_query = """
                    select he.id as eid,
                    he.name as employee_name,
                    he.emp_id as emp_id,
                    sum(hla.number_of_days) as total_days,
                    hla.holiday_status_id,
                    hlt.name as leave_type
                    from hr_employee he
                    left join hr_leave_allocation hla on hla.employee_id = he.id
                    left join  hr_leave_type hlt on hla.holiday_status_id = hlt.id
                    where he.company_id=%s and hla.date_from >= '%s' and hla.date_to <= '%s' and hla.state = 'validate'
                    """ % (
            self.company_id.id,
            start_at,
            end_at,
        )

        leave_query = """
                select he.id as eid,
                    he.name as employee_name,
                    he.emp_id as emp_id,
                    sum(hl.number_of_days) as total_days,
                    hl.holiday_status_id,
                    hlt.name as leave_type
                    from hr_employee he
                    left join hr_leave hl on hl.employee_id = he.id
                    left join  hr_leave_type hlt on hl.holiday_status_id = hlt.id
                    where he.company_id=%s and hl.request_date_from >= '%s' and hl.request_date_to <= '%s'
                     and hl.state = 'validate'
        """ % (
            self.company_id.id,
            self.start_date,
            self.end_date,
        )

        allocation_query += (
            """and he.id = %s""" % str(employee_ids[0])

            if len(employee_ids) == 1
            else """and he.id in %s""" % str(tuple(employee_ids))
        )

        allocation_query += """group by hla.holiday_status_id, hlt.name, hla.employee_id,he.name,he.id"""
        self.env.cr.execute(allocation_query)
        row_lines = self.env.cr.dictfetchall()

        for row in row_lines:
            leave_report_data[row["eid"]]["leave"][row["leave_type"]][
                "remaining"
            ] = row["total_days"]

        leave_query += (
            """and he.id = %s""" % str(employee_ids[0])

            if len(employee_ids) == 1
            else """and he.id in %s""" % str(tuple(employee_ids))
        )
        leave_query += (
            """group by hl.holiday_status_id, hlt.name, hl.employee_id,he.name,he.id"""
        )
        self.env.cr.execute(leave_query)
        leave_row_lines = self.env.cr.dictfetchall()

        for row in leave_row_lines:
            leave_report_data[row["eid"]]["leave"][row["leave_type"]]["remaining"] = (
                leave_report_data[row["eid"]]["leave"][row["leave_type"]]["remaining"]
                - row["total_days"]
            )
            leave_report_data[row["eid"]]["leave"][row["leave_type"]]["used"] = row[
                "total_days"
            ]

        for rec in self:
            rec.rows = leave_report_data
            rec.leave_types = sorted(
                self.env["hr.leave.type"].search([]).mapped("name")
            )

    def preview_pdf(self):
        self._compute_data()
        return self.env.ref(
            "misl_leave.employee_leave_report_all_preview"
        ).report_action(self)
