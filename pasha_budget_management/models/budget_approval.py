from odoo import models, fields


class InheritedApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add=[('project', 'Budget'), ('product', 'Costing')],
        ondelete={'project': 'set default', 'product': 'set default'},
    )
