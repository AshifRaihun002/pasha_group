from odoo import fields, models


class ResourceCalendar(models.Model):
    _inherit = "resource.calendar"

    attendance_computed_at = fields.Datetime()
