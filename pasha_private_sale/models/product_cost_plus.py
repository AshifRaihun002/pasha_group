# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ProductCostPlus(models.Model):
    _name = 'product.cost.plus'
    _description = 'Product Cost Plus Pricing'
    _rec_name = 'name'

    name = fields.Char(string='Name', required=True)
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True,
        domain=[('type', '!=', 'service')]
    )
    bom_id = fields.Many2one(
        'mrp.bom',
        string='Bill of Materials',
        domain="[('product_id', '=', product_id)]"
    )
    unit_price = fields.Float(
        string='Unit Price',
        compute='_compute_unit_price',
        store=True,
        digits='Product Price'
    )
    cost_plus_line_ids = fields.One2many(
        'product.cost.plus.line',
        'cost_plus_id',
        string='Additional Costs'
    )
    active = fields.Boolean(string='Active', default=True)

    @api.depends('bom_id', 'cost_plus_line_ids', 'cost_plus_line_ids.value',
                 'cost_plus_line_ids.cost_type')
    def _compute_unit_price(self):
        """Calculate unit price from BOM and additional costs"""
        for record in self:
            # Start with BOM cost
            base_cost = 0.0
            if record.bom_id:
                # Get the unit cost from BOM
                base_cost = record.bom_id.product_id.standard_price or 0.0

            # Calculate total with additional costs
            total_price = base_cost
            for line in record.cost_plus_line_ids:
                if line.cost_type == 'amount':
                    total_price += line.value
                elif line.cost_type == 'percentage':
                    total_price += (total_price * line.value / 100.0)

            record.unit_price = total_price

    @api.constrains('product_id')
    def _check_product_unique(self):
        """Ensure only one cost plus record per product"""
        for record in self:
            if record.product_id:
                existing = self.search([
                    ('product_id', '=', record.product_id.id),
                    ('id', '!=', record.id)
                ])
                if existing:
                    raise ValidationError(
                        f"Cost Plus pricing already exists for product {record.product_id.name}. "
                        f"Please update the existing record instead."
                    )


class ProductCostPlusLine(models.Model):
    _name = 'product.cost.plus.line'
    _description = 'Product Cost Plus Line'

    cost_plus_id = fields.Many2one(
        'product.cost.plus',
        string='Cost Plus',
        required=True,
        ondelete='cascade'
    )
    cost_item_id = fields.Many2one(
        'product.product',
        string='Cost Item',
        required=True,
        domain=[('type', '=', 'service')]
    )
    cost_type = fields.Selection(
        [
            ('amount', 'Amount'),
            ('percentage', 'Percentage of Unit Price')
        ],
        string='Cost Type',
        required=True,
        default='amount'
    )
    value = fields.Float(
        string='Value',
        required=True,
        digits='Product Price'
    )
    sequence = fields.Integer(string='Sequence', default=10)

    @api.constrains('value')
    def _check_value(self):
        """Validate value based on cost type"""
        for record in self:
            if record.cost_type == 'percentage' and (record.value < 0 or record.value > 100):
                raise ValidationError("Percentage value must be between 0 and 100.")
            if record.value < 0:
                raise ValidationError("Value cannot be negative.")

