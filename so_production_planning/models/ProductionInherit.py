from odoo import models, fields, api

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    so_planning_id = fields.Many2one('so.production.planning', string='Production Planning')

    allowed_product_ids = fields.Many2many(
        'product.product',
        string='Allowed Products',
        compute='_compute_allowed_products',
        store=False
    )

    @api.depends('so_planning_id')
    def _compute_allowed_products(self):
        for record in self:
            if record.so_planning_id:
                products = record.so_planning_id.planned_product_ids.mapped('product_id')
                record.allowed_product_ids = products if products else self.env['product.product']
            else:
                record.allowed_product_ids = self.env['product.product'].search([])

    # @api.onchange('so_planning_id')
    # def _onchange_so_planning_id(self):
    #     domain = {}
    #     if self.so_planning_id:
    #         # Get product IDs from planned products
    #         product_ids = self.so_planning_id.planned_product_ids.mapped('product_id').ids
    #         # Set domain for product_id field
    #         domain['product_id'] = [('id', 'in', product_ids)]
    #
    #         # Optional: Auto-set the first product if only one exists
    #         if len(product_ids) == 1:
    #             self.product_id = product_ids[0]
    #
    #     return {'domain': domain}