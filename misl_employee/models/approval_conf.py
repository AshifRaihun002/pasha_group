from odoo import models, fields, api, _


class CSApprovalConfig(models.Model):

    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('settlement', 'Final Settlement')],
        ondelete={'settlement': 'set default'}
    )