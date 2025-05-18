from odoo import api, fields, models, _


class InheritPurchaseOrder(models.Model):
    _order = 'id desc'
    _inherit = 'purchase.order'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating', required=True)


class PurchaseOrderLineExt(models.Model):
    _inherit = 'purchase.order.line'

    tender_id = fields.Many2one('tender.floating', string='Tender Floating', required=True)
    tender_line_id = fields.Many2one('tender.floating.line', string='Tender Floating line', required=True)
