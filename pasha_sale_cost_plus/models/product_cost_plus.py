# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ProductCostPlusInherit(models.Model):
    _inherit = 'product.cost.plus'

    bom_price = fields.Float(compute='_compute_bom_price', string='Bom Price', store=True)

    @api.depends('bom_id', 'bom_price')
    def _compute_bom_price(self):
        for record in self:
            if record.bom_id:
                pro_cost = 0
                for b_l in record.bom_id.bom_line_ids:
                    pro_cost += b_l.product_id.recent_price * b_l.product_qty
                record.bom_price = pro_cost

    additional_cost = fields.Float(compute='_compute_additional_cost', string='Additional Costs', store=True)

    @api.depends('bom_price', 'cost_plus_line_ids', 'cost_plus_line_ids.value', 'cost_plus_line_ids.cost_type')
    def _compute_additional_cost(self):
        for record in self:
            total_additional_cost = 0.0
            base_cost = record.bom_price or 0.0

            for line in record.cost_plus_line_ids:
                if line.cost_type == 'amount':
                    total_additional_cost += line.value
                elif line.cost_type == 'percentage':
                    # Calculate percentage based on BOM price
                    total_additional_cost += (record.bom_price * line.value / 100.0)

            record.additional_cost = total_additional_cost

    def open_bom_overview(self):
        self.ensure_one()

        # Get current action from context
        current_action_id = self.env.context.get('params', {}).get('action')

        if not current_action_id:
            # Fallback: try to get from active action
            current_action_id = self._context.get('active_action')

        # if not current_action_id:
        #     # If still not found, you might want to use a default
        #     current_action_id =   # or your default action ID

        return {
            'type': 'ir.actions.act_url',
            'url': '/odoo/action-%s/%s/mrp.bom/%s/action-694' % (
                current_action_id, self.id, self.bom_id.id
            ),
            'target': 'new',
        }

    @api.depends('bom_id', 'cost_plus_line_ids', 'cost_plus_line_ids.value',
                 'cost_plus_line_ids.cost_type')
    def _compute_unit_price(self):
        """Calculate unit price from BOM and additional costs"""
        for record in self:
            # Skip computation if called from onchange or if manually set
            # Only auto-calculate if there's a BOM or cost lines
            if not record.bom_id and not record.cost_plus_line_ids:
                # No BOM and no cost lines: allow manual entry
                if not record.unit_price:
                    record.unit_price = 0.0
                continue

            # Start with BOM cost or current manual value
            base_cost = 0.0
            if record.bom_id:
                # Get the unit cost from BOM
                pro_cost = 0
                for b_l in record.bom_id.bom_line_ids:
                    pro_cost += b_l.product_id.recent_price*b_l.product_qty
                base_cost = pro_cost
            elif record.unit_price:
                # If no BOM but has manual price, use it as base
                base_cost = record.unit_price

            # Calculate total with additional costs
            total_price = base_cost
            for line in record.cost_plus_line_ids:
                if line.cost_type == 'amount':
                    total_price += line.value
                elif line.cost_type == 'percentage':
                    total_price += (record.bom_price * line.value / 100.0)

            record.unit_price = total_price