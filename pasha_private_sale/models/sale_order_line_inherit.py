from odoo import fields, models


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    warranty_days = fields.Integer(
        string='Warranty (Days)',
        help='Warranty period in days for this product'
    )

