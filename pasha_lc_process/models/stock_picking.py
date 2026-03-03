from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError
from datetime import datetime


class StockPicking(models.Model):
    _inherit = "stock.picking"

    lc_id = fields.Many2one(
        related="purchase_id.lc_id", store=False, readonly=True
    )

    def button_validate(self):
        res = super().button_validate()

        # after validation, recompute shipment line return qty for return moves
        done_pickings = self.filtered(lambda p: p.state == 'done')
        if not done_pickings:
            return res

        return_moves = done_pickings.move_ids.filtered(lambda m: m.origin_returned_move_id)
        if not return_moves:
            return res

        shipment_lines = return_moves.mapped('shipment_line_id').filtered(lambda l: l)
        if shipment_lines:
            shipment_lines.invalidate_recordset(['return_qty'])
            shipment_lines._compute_return_qty()

        return res

class StockMove(models.Model):
    _inherit = "stock.move"

    shipment_id = fields.Many2one("lc.shipment", string="Shipment")
    shipment_line_id = fields.Many2one("lc.shipment.line", string="Shipment Line")


class StockMoveLine(models.Model):
    _inherit = 'stock.move.line'

    shipment_id = fields.Many2one(
        'lc.shipment',
        string='LC Shipment',
        related='move_id.shipment_id',
        store=True
    )

    shipment_line_id = fields.Many2one(
        'lc.shipment.line',
        string='Shipment Line',
        related='move_id.shipment_line_id',
        store=True
    )


class AccountMoveInherit(models.Model):
    _inherit = 'account.move'

    lc_shipment_id = fields.Many2one(
        'lc.shipment',
        string='LC Shipment',
        copy=False,
        ondelete='set null',
        index=True
    )


class AccountMoveLineInherit(models.Model):
    _inherit = 'account.move.line'

    lc_shipment_id = fields.Many2one(
        'lc.shipment',
        string='LC Shipment',
        related='move_id.lc_shipment_id',
        store=True,
        readonly=True,
        index=True
    )

    lc_shipment_line_id = fields.Many2one(
        'lc.shipment.line',
        string='Shipment Line',
        copy=False,
        ondelete='set null',
        index=True
    )