from odoo import api, fields, models


class InheritResourceCalendar(models.Model):
    _inherit = "resource.calendar"

    attendance_rule = fields.Selection(
        [
            ("min_in_max_out", "First Check In - Last Check Out"),
            ("odd_in_even_out", "Odd Check In - Even Check Out"),
        ],
        string="Attendance Rule",
        default="min_in_max_out",
        required=True,
        tracking=True,
    )
    is_grace_allowed = fields.Boolean(string="Grace Allowed", default=False)

    grace_minute_late = fields.Integer(
        string="Allow Late Check In (Minutes)", default=0
    )
    grace_minute_early = fields.Integer(
        string="Allow Early Check Out (Minutes)", default=0
    )

    # deduct_lE = fields.Boolean(
    #     string="Payslip Deduct-Late/Early Leave",
    #     default=False,
    # )
    #
    # deduct_salary_leave = fields.Char()
    # early_leave_days = fields.Char()
    #
    # deduct_salary_attendance = fields.Char()
    # late_attendance_days = fields.Char()
    #
    deduction_type = fields.Selection(
        [
            ("day", "Day Wise"),
            ("minute", "Per Minute Basis"),
        ],
        string="Deduction Type",
    )

    @api.onchange("is_grace_allowed")
    def _onchange_is_grace_allowed(self):
        if not self.is_grace_allowed:
            self.grace_minute_early = None
            self.grace_minute_late = None


class ResourceCalendarAttendance(models.Model):
    _inherit = "resource.calendar.attendance"

    day_period = fields.Selection(
        selection_add=[("night", "Night")], ondelete={"night": "set default"}
    )

    @api.onchange("hour_from", "hour_to")
    def _onchange_hours(self):
        # avoid wrong order
        self.hour_to = max(self.hour_to, self.hour_from)
        # avoid negative or after midnight
        self.hour_from = min(self.hour_from, 23.99)
        self.hour_from = max(self.hour_from, 0.0)
        self.hour_to = max(self.hour_to, 0.0)
        if self.day_period == "night":
            self.hour_to = min(self.hour_to, 47.99)
        else:
            self.hour_to = min(self.hour_to, 24)
