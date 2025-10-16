from odoo import models, fields,api
from datetime import datetime


class InventoryCustomReportWizard(models.TransientModel):
    _name = "inventory.custom.report.wizard"
    _description = "Inventory Custom Report Wizard"

    from_date = fields.Date(string='Date From', required=True)
    to_date = fields.Date(string="To Date", required=True)

    product_ids = fields.Many2many(
        'product.product',
        string="Products",
        required=False,
    )
    category_id = fields.Many2one(
        'product.category',
        string="Product Category"
    )
    warehouse_id = fields.Many2one(
        'stock.warehouse',
        string="Warehouse",
        required=True
    )

    location_ids = fields.Many2many(
        'stock.location',
        string="Locations",
        required=True,
        domain="[('id', 'in', allowed_location_ids)]"
    )

    allowed_location_ids = fields.Many2many(
        'stock.location',
        string="Allowed Locations",
        compute='_compute_allowed_locations',
        store=False
    )

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        index=True,
        default=lambda self: self.env.company
    )

    @api.depends('warehouse_id')
    def _compute_allowed_locations(self):
        for rec in self:
            if rec.warehouse_id:
                rec.allowed_location_ids = self.env['stock.location'].search([
                    ('id', 'child_of', rec.warehouse_id.view_location_id.id)
                ])
            else:
                rec.allowed_location_ids = self.env['stock.location'].search([])

    @api.onchange('warehouse_id')
    def _onchange_warehouse_id(self):
        self.location_ids = [(5, 0, 0)]  # clear selections when warehouse changes

    def get_detailed_report_data(self):
        report_data = []
        date_from = datetime.combine(self.from_date, datetime.min.time())
        date_to = datetime.combine(self.to_date, datetime.max.time())

        domain = []
        if self.category_id:
            domain.append(('categ_id', 'child_of', self.category_id.id))
        if self.product_ids:
            domain.append(('id', 'in', self.product_ids.ids))

        products = self.env['product.product'].sudo().search(domain or [])

        for product in products:
            move_line = self.env['stock.move.line'].sudo()
            move_obj = self.env['stock.move'].sudo()
            location_ids = self.location_ids.ids

            # --- Opening Quantities ---
            opening_in = sum(move_line.search([
                ('product_id', '=', product.id),
                ('location_dest_id', 'in', location_ids),
                ('date', '<', date_from),
                ('state', '=', 'done')
            ]).mapped('quantity'))

            opening_out = sum(move_line.search([
                ('product_id', '=', product.id),
                ('location_id', 'in', location_ids),
                ('date', '<', date_from),
                ('state', '=', 'done')
            ]).mapped('quantity'))

            opening_qty = opening_in - opening_out

            # --- Total Movements in Period ---
            total_incoming = sum(move_line.search([
                ('product_id', '=', product.id),
                ('location_dest_id', 'in', location_ids),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('state', '=', 'done')
            ]).mapped('quantity'))

            total_outgoing = sum(move_line.search([
                ('product_id', '=', product.id),
                ('location_id', 'in', location_ids),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('state', '=', 'done')
            ]).mapped('quantity'))

            closing_qty = opening_qty + total_incoming - total_outgoing
            unit_cost = product.standard_price or 0.0


            # --- 🟢 Purchased Quantity (Net of Returns) ---
            purchase_moves = move_obj.search([
                ('product_id', '=', product.id),
                ('picking_id.picking_type_id.code', '=', 'incoming'),
                ('state', '=', 'done'),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('location_dest_id', 'in', location_ids),
            ])

            # Separate returns
            purchase_return_moves = move_obj.search([
                ('product_id', '=', product.id),
                ('origin_returned_move_id', '!=', False),
                ('picking_id.picking_type_id.code', '=', 'outgoing'),
                ('state', '=', 'done'),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('location_dest_id', 'in', location_ids),
            ])

            # --- 🟢 Issued Quantity (Internal Transfers/Consumption) ---
            issued_moves = move_obj.search([
                ('product_id', '=', product.id),
                ('location_id', 'in', location_ids),
                ('state', '=', 'done'),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('picking_id.picking_type_id.code', '!=', 'outgoing'),
            ])

            delivered_moves = move_obj.search([
                ('product_id', '=', product.id),
                ('location_id', 'in', location_ids),
                ('state', '=', 'done'),
                ('date', '>=', date_from),
                ('date', '<=', date_to),
                ('picking_id.picking_type_id.code', '=', 'outgoing'),
            ])

            issued_qty = sum(issued_moves.mapped('product_uom_qty'))
            issued_value = issued_qty * unit_cost

            delivered_qty = sum(delivered_moves.mapped('product_uom_qty'))
            delivered_value = delivered_qty * unit_cost

            received_qty = sum(purchase_moves.mapped('product_uom_qty')) - sum(
                purchase_return_moves.mapped('product_uom_qty'))
            received_value = received_qty * unit_cost

            # --- Values ---
            opening_value = opening_qty * unit_cost
            closing_value = closing_qty * unit_cost
            after_issued_closing_qty = opening_qty + received_qty - issued_qty - delivered_qty
            after_issued_closing_value = after_issued_closing_qty * unit_cost

            product_dict = {
                'id': product.id,
                'name': product.display_name,
                'category': product.categ_id.display_name,
                'product_uom': product.uom_id.name,
                'opening_qty': opening_qty,
                'total_incoming': total_incoming,
                'total_outgoing': total_outgoing,
                'after_issued_closing_qty': after_issued_closing_qty,
                'closing_qty': closing_qty,
                'unit_cost': unit_cost,
                'opening_value': opening_value,
                'received_qty': received_qty,
                'received_value': received_value,
                'issued_qty': issued_qty,
                'issued_value': issued_value,
                'delivered_qty': delivered_qty,
                'delivered_value': delivered_value,
                'after_issued_closing_value': after_issued_closing_value,
                'closing_value': closing_value,
            }

            report_data.append(product_dict)

        return {'report_data': report_data}

    def action_print_report(self):
        """Just print static PDF"""
        return self.env.ref('pasha_inventory_report.report_inventory_custom_pdf').report_action(self)

    def action_print_second_report(self):
        """Print second report"""
        return self.env.ref('pasha_inventory_report.report_inventory_second_pdf').report_action(self)

    def action_print_wip_report(self):
        """Print WIP report"""
        return self.env.ref('pasha_inventory_report.report_inventory_second_pdf').report_action(self)

