import datetime

from odoo import api, fields, models


class EmployeeWiseLeaveReport(models.TransientModel):
    _name = "employee.wise.leave.report"
    _description = "Employee Wise Leave Report"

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

    def _default_employee(self):
        return self.env["hr.employee"].search([("user_id", "=", self.env.uid)], limit=1)

    def _default_department(self):
        return (
            self.env["hr.employee"]
            .search([("user_id", "=", self.env.uid)], limit=1)
            .department_id
        )

    # create_date = fields.Datetime(default=fields.Datetime.now,string="Created on",store= "True")
    company_id = fields.Many2one(
        "res.company", string="Company", default=_get_default_company
    )
    department_id = fields.Many2one(
        "hr.department",
        string="Department",
        default=_default_department,
        domain="['|', ('company_id', '=', False), ('company_id', '=', company_id)]",
    )
    section_id = fields.Many2one(
        "hr.section",
        string="Section",
        domain="['|', ('company_id', '=', company_id), ('company_id', '=', False), '|', ('department_id', '=', department_id), ('department_id', '=', False)]",
    )
    employee_id = fields.Many2one(
        "hr.employee", string="Employee", required=True, default=_default_employee
    )
    start_date = fields.Date(
        string="Start Date", default=_get_default_start_date, required=True
    )
    end_date = fields.Date(
        string="End Date", default=_get_default_end_date, required=True
    )

    @api.onchange("company_id", "department_id", "section_id")
    def onchange_employee_domain(self):
        self.ensure_one()
        domain = []

        if self.company_id:
            domain += [("company_id", "=", self.company_id.id)]

        if self.department_id:
            domain += [("department_id", "=", self.department_id.id)]

        if self.section_id:
            domain += [("section_id", "=", self.section_id.id)]

        return {"domain": {"employee_id": domain}}

    def _build_contexts(self, data):
        date_from = data["form"]["start_date"]
        date_to = data["form"]["end_date"]
        employee_id = data["form"]["employee_id"][0]
        employee = self.sudo().env["hr.employee"].browse(employee_id)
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
                    where hla.date_from >= '%s' and hla.date_to <= '%s' and hla.state = 'validate'
                    and he.id = %s
                    group by hla.holiday_status_id, hlt.name, hla.employee_id,he.name,he.id
                    """ % (
            date_from,
            date_to,
            employee_id,
        )
        self.env.cr.execute(allocation_query)
        row_lines = self.env.cr.dictfetchall()
        leave_type_obj = self.env["hr.leave.type"].search([])
        employee_leave_data = {
            "name": employee.name,
            "emp_id": employee.emp_id,
            "leave": {
                leave_type.name: {"used": 0, "remaining": 0, "allocate": 0}
                for leave_type in leave_type_obj
            },
        }
        for line in row_lines:
            employee_leave_data["leave"][line["leave_type"]]["allocate"] = line[
                "total_days"
            ]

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
                    where hl.request_date_from >= '%s' and hl.request_date_to <= '%s'
                     and hl.state = 'validate' and he.id=%s
                     group by hl.holiday_status_id, hlt.name, hl.employee_id,he.name,he.id
        """ % (
            date_from,
            date_to,
            employee_id,
        )

        self.env.cr.execute(leave_query)
        leave_row_lines = self.env.cr.dictfetchall()
        for row in leave_row_lines:
            employee_leave_data["leave"][row["leave_type"]]["remaining"] = (
                employee_leave_data["leave"][row["leave_type"]]["allocate"]
                - row["total_days"]
            )
            employee_leave_data["leave"][row["leave_type"]]["used"] = row["total_days"]

        return employee_leave_data

    def preview_pdf(self):
        self.ensure_one()
        data = {}
        data["form"] = self.read()[0]
        rows = self._build_contexts(data)
        data["rows"] = rows
        company_info = {
            "name": self.company_id.name,
            "logo": self.company_id.logo,
            "address": self.company_id.partner_id.contact_address_complete,
            "phone": self.company_id.phone,
            "email": self.company_id.email,
            "fax": self.company_id.fax,
        }
        data["company_info"] = company_info
        data["footers"] = {
            "date_time": datetime.datetime.now(),
            "printed_by": self.env.user.name,
        }

        return self.env.ref(
            "misl_leave.employee_wise_leave_report_preview"
        ).report_action(self, data=data)
