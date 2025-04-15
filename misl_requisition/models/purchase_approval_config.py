from odoo import models, fields, api, _

class InheritApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(
        selection_add = [('use', 'Master Requisition'), ('purchase', 'Purchase Requisition'),('inventory', 'Inventory Requisition')],
        ondelete={'use': 'set default', 'purchase': 'set default', 'inventory': 'set default'}
    )
# ondelete={'id': 'set default', 'mobile': 'set default', 'email': 'set default'}


class InheritApprovalConfigLine(models.Model):
    _inherit = "approval.line"

    approval_type = fields.Selection(related="config_id.approval_type")