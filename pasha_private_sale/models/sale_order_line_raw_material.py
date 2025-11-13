from odoo import models, fields, api


class SaleOrderLineRawMaterial(models.Model):
    _name = 'sale.order.line.raw.material'
    _description = 'Sale Order Line Raw Material'

    sale_line_id = fields.Many2one(
        'sale.order.line', 
        string="Sale Order Line",
        required=True, 
        ondelete='cascade'
    )

    product_id = fields.Many2one(
        'product.product', 
        string="Raw Material",
        required=True,
        domain=lambda self: [
            '|',
            ('company_id', '=', False),
            ('company_id', '=', self.env.company.id)
        ]
    )
    
    row_material_type = fields.Selection(
        [('Incoming', 'Incoming'), ('Outgoing', 'Outgoing')],
        string="Material Type"
    )

    quantity = fields.Integer(string="Quantity", default=1)

    raw_material_description = fields.Html(string="Description")

