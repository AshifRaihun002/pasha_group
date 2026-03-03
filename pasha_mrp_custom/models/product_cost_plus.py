# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ProductCostPlus(models.Model):
    _name = 'product.cost.plus'
    _description = 'Product Cost Plus Pricing'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _rec_name = 'name'

    name = fields.Char(string='Name', required=True, tracking=True)
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        required=True,
        domain=[('type', '!=', 'service')],
        tracking=True
    )
    bom_id = fields.Many2one(
        'mrp.bom',
        string='Bill of Materials',
        domain="[('product_id', '=', product_id)]",
        tracking=True
    )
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
    @api.depends('cost_plus_line_ids', 'cost_plus_line_ids.value')
    def _compute_additional_cost(self):
        for record in self:
            cost = 0.0
            for line in record.cost_plus_line_ids:
                cost += line.value
            record.additional_cost = cost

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


    unit_price = fields.Float(
        string='Unit Price',
        compute='_compute_unit_price',
        store=True,
        readonly=False,
        digits='Product Price',
        tracking=True,
        help='Automatically calculated from BOM and additional costs. Can be manually edited if needed.'
    )
    cost_plus_line_ids = fields.One2many(
        'product.cost.plus.line',
        'cost_plus_id',
        string='Additional Costs'
    )
    active = fields.Boolean(string='Active', default=True, tracking=True)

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
                    total_price += (total_price * line.value / 100.0)

            record.unit_price = total_price

    # def action_archive(self):
    #     """Archive the cost plus record"""
    #     self.write({'active': False})
    #
    # def action_unarchive(self):
    #     """Unarchive the cost plus record"""
    #     self.write({'active': True})

    # @api.constrains('product_id')
    # def _check_product_unique(self):
    #     """Ensure only one cost plus record per product"""
    #     for record in self:
    #         if record.product_id:
    #             existing = self.search([
    #                 ('product_id', '=', record.product_id.id),
    #                 ('id', '!=', record.id)
    #             ])
    #             if existing:
    #                 raise ValidationError(
    #                     f"Cost Plus pricing already exists for product {record.product_id.name}. "
    #                     f"Please update the existing record instead."
    #                 )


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

