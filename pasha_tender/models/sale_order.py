from odoo import api, fields, models, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    tender_id = fields.Many2one('tender.floating', string='Tender')
    is_tender_sale = fields.Boolean(string='Is Tender Sale?')

    def action_confirm(self):
        res = super().action_confirm()
        for sale_order in self:
            if sale_order.tender_id:
                for line in sale_order.order_line:
                    if line.noa_line_id:
                        awarded_qty = line.noa_line_id.noa_qty

                        sold_qty = line.noa_line_id.sold_qty
                        total_amount = line.noa_line_id.total_amount
                        actual_sold = sold_qty + line.product_uom_qty

                        if actual_sold > awarded_qty:
                            raise UserError(_("You cannot sell more than awarded quantity!"))

                        line.noa_line_id.sudo().write({
                            'sold_qty': actual_sold,
                            'total_amount': total_amount + line.price_subtotal
                        })

        return res


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    tender_id = fields.Many2one('tender.floating', string='Tender')
    noa_line_id = fields.Many2one('noa.line', string='Awarded Line')
