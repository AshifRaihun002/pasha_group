# -*- coding: utf-8 -*-

from odoo import models, fields, api


class RepairOrder(models.Model):
    _inherit = 'repair.order'

    picking_id = fields.Many2one(
        'stock.picking', 'Return/Delivery', check_company=True,
        domain="[('product_id', '=?', product_id), ('sale_id', '=?', repair_sale_id)]",
        copy=False, help="Return Order from which the product to be repaired comes from.")

    repair_sale_id = fields.Many2one(
        'sale.order', 'Repair Sale Order', check_company=True,
        domain="[('partner_id', '=?', partner_id)]",
        copy=False, help="Sale Order associated with the repair."
    )

    @api.onchange('repair_sale_id')
    def _compute_project_id(self):
        """
        Compute project_id from repair_sale_id
        """
        for repair in self:
            if repair.repair_sale_id and repair.repair_sale_id.project_id:
                repair.project_id = repair.repair_sale_id.project_id.id
            else:
                repair.project_id = False

    @api.onchange('picking_id')
    def _onchange_picking_id(self):
        """
        When picking_id changes, update product_location_src_id based on picking type.
        If picking is outgoing, set source location to Partners/Customers location.
        """
        if self.picking_id:
            # Check if the picking type is outgoing (delivery)
            if self.picking_id.picking_type_id.code == 'outgoing':
                # Get the Partners/Customers location
                customer_location = self.env.ref('stock.stock_location_customers', raise_if_not_found=False)
                if customer_location:
                    self.product_location_src_id = customer_location.id
            # For other picking types (incoming, internal), keep the current logic or reset
            elif self.picking_id.picking_type_id.code in ['incoming', 'internal']:
                # Keep existing behavior - you can modify this as needed
                pass
