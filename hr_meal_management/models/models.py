# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.tools.safe_eval import datetime


class FoodLog(models.Model):
    _name = 'hr.food.log'
    _description = 'Food Consumption Log'


    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    food_item_id = fields.Many2one('product.product', string='Food Item', domain="[('tracking', '=', 'lot')]",
                                   required=True)
    quantity_consumed = fields.Integer(string='Quantity Consumed', default=1, required=True)
    lot_id = fields.Many2one('stock.lot', string='Lot Number', required=True)
    consumption_date = fields.Date(string='Consumption Date', default=fields.Date.today, required=True)
    contribution_type = fields.Selection(related='employee_id.contribution_type', string='Contribution Type',)

    # Override create method to trigger consumption action after import
    food_amount = fields.Float(string='Food Amount', compute='_compute_food_amount', store=True)

    @api.depends('employee_id')
    def _compute_display_name(self):
        for rec_name in self:
            rec_name.display_name = f"{rec_name.employee_id.name}/{str(fields.Date.today())}"

    @api.depends('lot_id', 'quantity_consumed')
    def _compute_food_amount(self):
        for log in self:
            lot = log.lot_id
            if lot:
                # Find the stock moves associated with the lot
                stock_moves = self.env['stock.move.line'].search([
                    ('lot_id', '=', lot.id),
                    ('product_id', '=', log.food_item_id.id),
                ]).mapped('move_id')

                if stock_moves:
                    # Find the corresponding valuation layers for these stock moves
                    valuation_layers = self.env['stock.valuation.layer'].search([
                        ('stock_move_id', 'in', stock_moves.ids),
                        ('product_id', '=', log.food_item_id.id)
                    ], limit=1, order="create_date desc")

                    if valuation_layers:
                        log.food_amount = valuation_layers.unit_cost * log.quantity_consumed
                    else:
                        log.food_amount = 0.0
                else:
                    log.food_amount = 0.0
            else:
                log.food_amount = 0.0

    @api.model_create_multi
    def create(self, vals_list):
        record = super(FoodLog, self).create(vals_list)

        # Trigger the consume action after creating the record
        record.action_consume()

        return record

    def action_consume(self):
        for log in self:
            picking = self.env['stock.picking'].create({
                'picking_type_id': self.env.ref('stock.picking_type_internal').id,  # Internal transfer
                'partner_id': self.employee_id.user_id.partner_id.id,  # You can set partner if needed, but here we leave it empty
                'location_id': log.employee_id.food_consumption_location.id,
                'location_dest_id': self.env.ref('hr_meal_management.stock_location_employee').id,
                'scheduled_date': log.consumption_date,  # Date of consumption
                'move_type': 'direct',  # Direct move type for the consumption
            })
            # Create stock move to decrease stock from Kitchen location
            stock_move = self.env['stock.move'].create({
                'name': 'Food Consumption: %s' % log.food_item_id.name,
                'product_id': log.food_item_id.id,
                'product_uom_qty': log.quantity_consumed,
                'product_uom': log.food_item_id.uom_id.id,
                'location_id': log.employee_id.food_consumption_location.id,
                'location_dest_id': self.env.ref('hr_meal_management.stock_location_employee').id,
                'picking_id': picking.id,
                # Internal transfer (or adjust as needed)
                'date': log.consumption_date,
            })

            # Create a stock move line for the lot number
            move_line = self.env['stock.move.line'].create({
                'move_id': stock_move.id,
                'product_id': log.food_item_id.id,
                'product_uom_id': log.food_item_id.uom_id.id,
                'quantity': log.quantity_consumed,
                'lot_id': log.lot_id.id,
                'location_id': log.employee_id.food_consumption_location.id,
                'location_dest_id': self.env.ref('hr_meal_management.stock_location_employee').id,
            })

            # Confirm and execute the stock move to reflect the changes in stock and trigger accounting
            picking.action_confirm()
            picking.button_validate()


class HREmployee(models.Model):
    _inherit = 'hr.employee'

    contribution_type = fields.Selection([('free', 'Free'), ('60_40', '60/40'), ('full_payment', 'Full Payment')],
                                         string="Contribution Type", required=True)

    food_consumption_location = fields.Many2one('stock.location', string="Food Consumption Location")
