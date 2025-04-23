from odoo import fields, models


class InheritHrEmployee(models.Model):
    _inherit = "hr.employee"

    last_attendance_id = fields.Many2one(
        groups="hr_attendance.group_hr_attendance_kiosk,hr_attendance.group_hr_attendance,base.group_user"
    )
