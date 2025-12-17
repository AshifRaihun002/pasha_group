from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InheritPurchaseOrder(models.Model):
    _inherit = 'money.requisition'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating')
    bid_package_no = fields.Char(string='BID Package', tracking=True)

    def action_view_tender(self):
        self.ensure_one()
        return {
            'name': _('Tender Floating'),
            'type': 'ir.actions.act_window',
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'domain': [('money_requisition_id', '=', self.id)],
            'context': {'create': False, 'delete': False}
        }


class PurchaseOrderLineExt(models.Model):
    _inherit = 'money.requisition.product.line'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating')
