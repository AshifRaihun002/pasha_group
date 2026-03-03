from odoo import models, fields

class ProductTemplateInherit(models.Model):
    _inherit = 'product.template'

    item_origin = fields.Selection(
        [('local', 'Local'), ('foreign', 'Foreign')],
        string='Item Origin',
        default='local',
        help='Indicates whether this product is Local or Foreign'
    )

    recent_price = fields.Float(default=0.0, string='Recent Price', tracking=True)

class ProductProduct(models.Model):
    _inherit = 'product.product'

    cost_plus_id = fields.Many2one(
        'product.cost.plus',
        string='Cost Plus Pricing',
        domain="[('product_id', '=', id)]",
        help='Cost plus pricing configuration for this product'
    )