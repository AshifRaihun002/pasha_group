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

    def action_view_tender(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchased Tender'),
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'domain': [('id', '=', self.tender_id.id)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }


class PurchaseOrderLineExt(models.Model):
    _inherit = 'purchase.order.line'

    tender_id = fields.Many2one('tender.floating', string='Tender Floating')

    @api.depends('tender_id')
    def _compute_price_unit_and_date_planned_and_name(self):
        res = super()._compute_price_unit_and_date_planned_and_name()
        for line in self:
            if line.order_id.tender_id:
                line.price_unit = line.tender_id.tender_price
            else:
                line.price_unit = 0.0
        return res
