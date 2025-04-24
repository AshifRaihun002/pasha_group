from odoo import fields, models


class ApprovalLine(models.Model):
    _inherit = "approval.config"

    approval_type = fields.Selection(
        selection_add=[("grn", "GRN")], ondelete={"grn": "set default"}
    )
