import logging

from odoo import _, api, fields, models, tools
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)


class AttendanceReportConfig(models.Model):
    _name = "attendance.report.config"
    _description = "Attendance Report Configuration"

    name = fields.Char()
    payroll_start_at = fields.Integer(default=26)
    company_id = fields.Many2one(
        "res.company",
        string="Company",
        ondelete="cascade",
        index=True,
        required=True,
        default=lambda self: self.env.company,
    )

    present_code = fields.Char(string="Present Code", default="P", size=2)
    absent_code = fields.Char(string="Absent Code", default="A", size=2)
    leave_code = fields.Char(string="Leave Code", default="L", size=2)
    unpaid_leave_code = fields.Char(string="Unpaid Leave Code", default="UL", size=2)
    holiday_code = fields.Char(string="Holiday Code", default="H", size=2)
    suspend_code = fields.Char(string="Suspend Code", default="S", size=2)
    movement_code = fields.Char(string="WFH Code", default="WH", size=2)

    present_color = fields.Char(string="Present Color", default="#28a745")
    absent_color = fields.Char(string="Absent Color", default="#dc3545")
    leave_color = fields.Char(string="Leave Color", default="#EDA435")
    unpaid_leave_color = fields.Char(string="Unpaid Leave Color", default="#EDA435")
    holiday_color = fields.Char(string="Holiday Color", default="#9664E8")
    suspend_color = fields.Char(string="Suspend Color", default="#343a40")
    movement_color = fields.Char(string="WFH Color", default="#1D9CF7")

    active = fields.Boolean(default=True)

    _sql_constraints = [
        ("company_id_uniq", "unique (company_id)", "The company must be unique!")
    ]

    @api.constrains("payroll_start_at")
    def _check_payroll_start_at(self):
        if self.payroll_start_at > 28 or self.payroll_start_at < 2:
            raise ValidationError(_("Enter Value Between 2-28 as Payroll Start At"))

    def name_get(self):
        """Get default name"""
        res = [(rec.id, str(rec.company_id.name)) for rec in self]
        return res
