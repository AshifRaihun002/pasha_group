from odoo import models, fields, api

class StockMove(models.Model):
    _inherit = 'stock.move'

    lot_domain_ids = fields.Binary(compute="_onchange_lot_ids_domain")

    @api.depends('product_id', 'picking_id.location_id')
    def _onchange_lot_ids_domain(self):
        for rec in self:
            if rec.product_id and rec.picking_id and rec.picking_id.location_id:
                quants = self.env['stock.quant'].search([
                    ('product_id', '=', rec.product_id.id),
                    ('location_id', 'child_of', rec.picking_id.location_id.id),
                    ('quantity', '>', 0),
                    ('lot_id', '!=', False)
                ])
                rec.lot_domain_ids = quants.mapped('lot_id').ids
            else:
                rec.lot_domain_ids = []


