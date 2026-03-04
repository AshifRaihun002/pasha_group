from odoo import fields, models, api, _
from odoo.exceptions import ValidationError

class SaleOrderLineInherit(models.Model):
    _inherit = 'sale.order.line'

    minimum_price = fields.Float(
        string='Minimum Price',
        default=0.0,
        store=True,
    )

    @api.onchange('cost_plus_id')
    def onchange_cost_plus_id(self):
        for record in self:
            record.minimum_price = record.cost_plus_id.unit_price
            record.price_unit = 0


    @api.constrains('price_unit', 'minimum_price')
    def _check_price_unit_against_minimum(self):
        for record in self:
            # Skip validation if minimum_price is 0 (not set)
            if record.price_unit < record.minimum_price:
                raise ValidationError(_(
                    'Unit price (%s) cannot be less than the minimum price (%s) for product: %s') % (
                        record.price_unit,
                        record.minimum_price,
                        record.product_id.display_name
                    ))