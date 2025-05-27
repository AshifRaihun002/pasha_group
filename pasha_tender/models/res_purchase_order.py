from odoo import api, fields, models, _


class InheritPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating')

    def button_confirm(self):
        res = super(InheritPurchaseOrder, self).button_confirm()
        for rec in self:
            for tender in rec.tender_ids:
                tender.state = 'purchased'
                tender.tender_publication_date = fields.Date.today()
                tender.purchase_order_id = rec.id

        return res

    def action_view_tender(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchased Tender'),
            'res_model': 'tender.floating',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.tender_ids.ids)],
            'context': {'create': False, 'edit': False, 'delete': False}
        }


class PurchaseOrderLineExt(models.Model):
    _inherit = 'purchase.order.line'

    tender_ids = fields.Many2many('tender.floating', string='Tender Floating')

    @api.depends('tender_ids')
    def _compute_price_unit_and_date_planned_and_name(self):
        res = super()._compute_price_unit_and_date_planned_and_name()
        for line in self:
            if line.order_id.tender_ids:
                line.price_unit = sum([tender.tender_price for tender in line.tender_ids])
            else:
                line.price_unit = 0.0
        return res
