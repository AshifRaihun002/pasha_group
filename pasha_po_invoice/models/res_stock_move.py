# -*- coding: utf-8 -*-
from odoo import models, api, _
from odoo.exceptions import ValidationError


class StockMove(models.Model):
    _inherit = 'stock.move'

    # @api.constrains('quantity')
    # def _check_quantity_done(self):
    #     for move in self:
    #         if (
    #                 move.quantity > move.product_uom_qty and
    #                 move.picking_id.picking_type_code == "incoming" and move.picking_id
    #         ):
    #             raise ValidationError(
    #                 _(
    #                     "The quantity done (%s) cannot be greater than the Demand quantity (%s) for the product %s."
    #                 ) % (move.quantity, move.product_uom_qty, move.product_id.display_name)
    #             )