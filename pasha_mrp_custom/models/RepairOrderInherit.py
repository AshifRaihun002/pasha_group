from email.policy import default

from odoo import models, fields, api

# Add to repair.order model
class RepairOrder(models.Model):
    _inherit = 'repair.order'
    _order = 'id desc'

    production_id = fields.Many2one(
        'mrp.production',
        string='Manufacturing Order',
        readonly=True
    )
    exception_repair = fields.Boolean(default=False)

    repair_adjustment_amount = fields.Float(
        string='Repair Adjustment Amount',
        compute='_compute_repair_adjustment',
        store=True
    )
    original_components_value = fields.Float(
        string='Original Components Value',
        compute='_compute_original_components_value',
        store=True
    )
    new_components_value = fields.Float(
        string='New Components Value',
        compute='_compute_new_components_value',
        store=True
    )



    @api.depends('move_ids', 'move_ids.price_unit', 'move_ids.repair_line_type')
    def _compute_original_components_value(self):
        for repair in self:
            repair.original_components_value = sum(
                repair.move_ids.filtered(lambda l: l.repair_line_type == 'remove').mapped('price_unit')
            )

    @api.depends('move_ids', 'move_ids.price_unit', 'move_ids.repair_line_type')
    def _compute_new_components_value(self):
        for repair in self:
            repair.new_components_value = sum(
                repair.move_ids.filtered(lambda l: l.repair_line_type == 'add').mapped('price_unit')
            )

    @api.depends('original_components_value', 'new_components_value')
    def _compute_repair_adjustment(self):
        for repair in self:
            repair.repair_adjustment_amount = repair.new_components_value - repair.original_components_value

    def action_repair_end(self):
        result = super(RepairOrder, self).action_repair_end()
        # Update sale order with repair adjustments
        if self.exception_repair:
            self._update_sale_order_with_adjustments()
        return result

    def _update_sale_order_with_adjustments(self):
        """Update the sale order with repair adjustment amounts"""
        for repair in self.filtered(lambda r: r.repair_sale_id and r.state == 'done'):
            sale_order = repair.repair_sale_id
            adjustment_amount = repair.repair_adjustment_amount

            if adjustment_amount != 0:
                # Create a new sale order line for the adjustment
                adjustment_product = self.env['product.product'].search([
                    ('default_code', '=', 'REPAIR_ADJUSTMENT')
                ], limit=1)

                if not adjustment_product:
                    # Create a service product for adjustments if it doesn't exist
                    adjustment_product = self.env['product.product'].create({
                        'name': 'Repair Adjustment',
                        'default_code': 'REPAIR_ADJUSTMENT',
                        'type': 'service',
                        'invoice_policy': 'order',
                        'list_price': 0,
                    })

                # Check if adjustment line already exists
                existing_adjustment_line = sale_order.order_line.filtered(
                    lambda l: l.product_id == adjustment_product and l.name == f'Repair Adjustment: {repair.name}'
                )

                if existing_adjustment_line:
                    # Update existing line
                    existing_adjustment_line.price_unit = adjustment_amount
                else:
                    # Create new adjustment line
                    self.env['sale.order.line'].create({
                        'order_id': sale_order.id,
                        'product_id': adjustment_product.id,
                        'name': f'Repair Adjustment: {repair.name}',
                        'product_uom_qty': 1,
                        'price_unit': adjustment_amount,
                        'product_uom': adjustment_product.uom_id.id,
                    })

    def action_cancel(self):
        result = super(RepairOrder, self).action_cancel()
        # Remove adjustment lines from sale order if repair is cancelled
        self._remove_adjustment_from_sale_order()
        return result

    def _remove_adjustment_from_sale_order(self):
        """Remove adjustment lines from sale order when repair is cancelled"""
        for repair in self.filtered(lambda r: r.repair_sale_id):
            adjustment_product = self.env['product.product'].search([
                ('default_code', '=', 'REPAIR_ADJUSTMENT')
            ], limit=1)

            if adjustment_product:
                adjustment_lines = repair.repair_sale_id.order_line.filtered(
                    lambda l: l.product_id == adjustment_product and repair.name in l.name
                )
                adjustment_lines.unlink()


class StockMoveInherit(models.Model):
    _inherit = 'stock.move'

    @api.onchange('product_id')
    def _product_onchange(self):
        for rec in self:
            if rec.product_id:
                rec.price_unit = rec.product_id.standard_price