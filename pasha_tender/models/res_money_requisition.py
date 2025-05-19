from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class InheritPurchaseOrder(models.Model):
    _order = 'id desc'
    _inherit = 'money.requisition'

    tender_id = fields.Many2one('tender.floating', string='Tender Floating')


class PurchaseOrderLineExt(models.Model):
    _inherit = 'money.requisition.product.line'

    tender_id = fields.Many2one('tender.floating', string='Tender Floating', required=True)
