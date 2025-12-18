from odoo import models, fields, api, _

class CSApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('move', 'Movement')],
        ondelete={'move': 'set default'}
    )

class ApprovalLine(models.Model):
    _inherit = 'approval.line'

    supervisor_can_approve = fields.Boolean(default=False)
    department_head_can_approve = fields.Boolean(default=False)