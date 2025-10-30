# -*- coding: utf-8 -*-

from odoo import models, api, _
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        """Override button_validate to check delivery advance percentage"""
        for picking in self:
            # Only validate for outgoing deliveries linked to a sale order
            if picking.picking_type_code == 'outgoing' and picking.sale_id:
                sale_order = picking.sale_id
                
                # Check if advance percentage meets delivery requirement
                if sale_order.advance_percentage < sale_order.so_delivery_advance:
                    raise UserError(_(
                        'Cannot validate the delivery!\n\n'
                        'The advance payment received (%.2f%%) is less than the required '
                        'Delivery Confirmation Advance (%.2f%%).\n\n'
                        'Sale Order: %s\n'
                        'Current Advance: %s / Total: %s = %.2f%%\n'
                        'Required: %.2f%%'
                    ) % (
                        sale_order.advance_percentage,
                        sale_order.so_delivery_advance,
                        sale_order.name,
                        sale_order.total_advance,
                        sale_order.amount_total,
                        sale_order.advance_percentage,
                        sale_order.so_delivery_advance
                    ))
        
        return super(StockPicking, self).button_validate()
