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
