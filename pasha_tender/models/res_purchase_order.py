from odoo import api, fields, models, _


class InheritPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    tender_id = fields.Many2one('tender.floating', string='Tender Floating')

    def button_confirm(self):
        res = super(InheritPurchaseOrder, self).button_confirm()
        for rec in self:
            if rec.tender_id:
                rec.tender_id.state = 'purchased'
                rec.tender_id.purchase_order_id = rec.id

        return res


class PurchaseOrderLineExt(models.Model):
    _inherit = 'purchase.order.line'

    tender_id = fields.Many2one('tender.floating', string='Tender Floating')
