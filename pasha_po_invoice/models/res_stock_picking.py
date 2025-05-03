# -*- coding: utf-8 -*-
from odoo import models, api, _
from odoo.exceptions import UserError

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def action_create_invoice_from_picking(self):
        AccountMove = self.env['account.move']
        created_invoices = self.env['account.move']

        for picking in self:
            if picking.state != 'done' or picking.picking_type_code != 'incoming':
                continue

            # Check if already invoiced (based on invoice_origin)
            already_invoiced = AccountMove.search([
                ('move_type', '=', 'in_invoice'),
                ('invoice_origin', '=', picking.name),
                ('state', '!=', 'cancel'),
            ], limit=1)

            if already_invoiced:
                raise UserError(_(
                    "An invoice has already been created for picking %s."
                ) % picking.name)
            # end check invoice

            partner = picking.partner_id
            purchase_lines = picking.move_ids.mapped('purchase_line_id').filtered(
                lambda l: l.qty_invoiced < l.qty_received
            )

            if not purchase_lines:
                continue

            # Create empty invoice first (to pass as context to _prepare_account_move_line)
            invoice = AccountMove.create({
                'move_type': 'in_invoice',
                'partner_id': partner.id,
                'invoice_origin': picking.name,
            })

            invoice_lines = []
            for po_line in purchase_lines:
                qty_to_invoice = po_line.qty_received - po_line.qty_invoiced
                if qty_to_invoice <= 0:
                    continue

                # Get prepared line and override quantity
                line_vals = po_line._prepare_account_move_line(move=invoice)
                line_vals['quantity'] = qty_to_invoice
                invoice_lines.append((0, 0, line_vals))

            if invoice_lines:
                invoice.write({'invoice_line_ids': invoice_lines})
                created_invoices += invoice

        if created_invoices:
            return {
                'type': 'ir.actions.act_window',
                'res_model': 'account.move',
                'view_mode': 'form',
                'res_id': created_invoices[0].id,
            }
        return {'type': 'ir.actions.act_window_close'}
