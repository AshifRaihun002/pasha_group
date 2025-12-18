from odoo import fields, models


class InheritApprovalConfig(models.Model):
    _inherit = "approval.config"

    allow_to_pay = fields.Boolean(string="Allow to Pay")
