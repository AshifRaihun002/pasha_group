# -*- coding: utf-8 -*-

from odoo import api, fields, models


class AttendanceReport(models.TransientModel):
    """Transient Model to generate HR Attendance Report"""

    _inherit = "attendance.report.wizard"

    operating_unit_id = fields.Many2one(
        "operating.unit",
        string="Operating Unit",
        default=lambda s: s.env.user.employee_id.operating_unit_id,
    )

    @api.onchange("company_id", "operating_unit_id", "department_ids")
    def set_employee_domain(self):
        res = super(AttendanceReport, self).set_employee_domain()
        emp_domain = res["domain"].get("employee_ids", [])
        dept_domain = res["domain"].get("department_ids", [])
        operating_unit_domain = res["domain"].get("operating_unit_id", [])

        operating_unit_domain.append(("company_id", "=?", self.company_id.id))

        emp_domain.append(("operating_unit_id", "=?", self.operating_unit_id.id))
        dept_domain.append(("operating_unit_id", "=?", self.operating_unit_id.id))

        return {
            "domain": {
                "employee_ids": emp_domain,
                "department_ids": dept_domain,
                "operating_unit_id": operating_unit_domain,
            }
        }

    def _get_attendance_data(self, domain: str = None):
        domain = None

        if self.operating_unit_id:
            domain = f"operating_unit_id = {self.operating_unit_id.id} AND "

        return super(AttendanceReport, self)._get_attendance_data(domain=domain)
