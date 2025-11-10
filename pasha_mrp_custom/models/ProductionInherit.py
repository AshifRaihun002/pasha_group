from email.policy import default

from openpyxl.styles.builtins import total

from odoo import models, fields, api, _
from odoo.api import readonly
from odoo.exceptions import UserError
import math
import logging

_logger = logging.getLogger(__name__)


class MrpProduction(models.Model):
    _inherit = 'mrp.production'
    _order = 'id desc'

    scrap_reproduction_count = fields.Integer(
        compute='_compute_scrap_reproduction_count',
        string='Reproduction Count'
    )
    parent_mo_id = fields.Many2one(
        'mrp.production',
        string='Parent Manufacturing Order',
        readonly=True
    )

    scrap_reproduction_ids = fields.One2many(
        'mrp.production',
        'parent_mo_id',
        string='Reproduction Scraps'
    )

    is_sr_created = fields.Boolean(string='Is SR Created', default=False, readonly=True, copy=False)

    store_requisition_count = fields.Integer(
        string="Store Requisition Count",
        compute="_compute_store_requisition_count"
    )

    def _compute_store_requisition_count(self):
        for rec in self:
            rec.store_requisition_count = self.env['requisition.master'].sudo().search_count([
                ('mo_origin', '=', rec.name), ('requisition_type', '=', 'use')
            ])

    def action_view_sr_requisition(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Store Requisition'),
            'view_mode': 'list,form',
            'res_model': 'requisition.master',
            'domain': [('mo_origin', '=', self.name), ('requisition_type', '=', 'use')],
            'target': 'current',
            'context': "{'create': False}",
        }


    def _compute_scrap_reproduction_count(self):
        for mo in self:
            mo.scrap_reproduction_count = self.env['mrp.production'].search_count([
                ('parent_mo_id', '=', mo.id),
            ])

    def action_view_reproductions(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Merged Budgets',
            'res_model': 'mrp.production',
            'domain': [('id', 'in', self.scrap_reproduction_ids.ids)],
            'view_mode': 'list,form',
            'target': 'current',
        }

    repair_order_ids = fields.One2many(
        'repair.order',
        'production_id',
        string='Repair Orders'
    )

    repair_order_count = fields.Integer(
        compute='_compute_repair_order_count',
        string='Repair Orders Count'
    )
    
    has_positive_raw_moves = fields.Boolean(
        string='Has Positive Raw Moves',
        compute='_compute_has_positive_raw_moves',
        store=False
    )

    # def _compute_has_positive_raw_moves(self):
    #     for mo in self:
    #         mo.has_positive_raw_moves = any(
    #             move.product_uom_qty > 0
    #             for move in mo.move_raw_ids.filtered(lambda m: m.product_id.type in ['consu',])
    #         )

    from odoo import models, fields, api, _
    from odoo.exceptions import UserError

    class MrpProduction(models.Model):
        _inherit = 'mrp.production'

        has_positive_raw_moves = fields.Boolean(
            string='Has Positive Raw Moves',
            compute='_compute_has_positive_raw_moves',
            store=False
        )

        @api.depends('move_raw_ids', 'move_raw_ids.product_uom_qty', 'move_raw_ids.quantity')
        def _compute_has_positive_raw_moves(self):
            """Compute whether any consumable raw move has shortage (needs requisition)."""
            for mo in self:
                has_shortage = False
                for move in mo.move_raw_ids.filtered(lambda m: m.product_id.type == 'consu'):
                    product = move.product_id

                    # Context-aware product quantities at source location
                    product_with_location = product.with_context(
                        location=mo.location_src_id.id,
                        compute_child=False
                    )

                    available_qty = product_with_location.qty_available
                    incoming_qty = product_with_location.incoming_qty
                    outgoing_qty = product_with_location.outgoing_qty

                    move_qty_required = move.product_uom_qty

                    # Forecasted availability logic aligned with your action method
                    forecasted_qty_at_source = move_qty_required - max(0, move.quantity)

                    # If shortage exists
                    if forecasted_qty_at_source < move_qty_required:
                        required_qty = forecasted_qty_at_source
                        if required_qty > 0:
                            has_shortage = True
                            break  # No need to check further moves

                mo.has_positive_raw_moves = has_shortage

    def _compute_repair_order_count(self):
        for mo in self:
            mo.repair_order_count = len(mo.repair_order_ids)

    # Uncomment if you want to create a repair order from the MO
    def action_create_repair(self):
        self.ensure_one()
        # Create repair order
        repair = self.env['repair.order'].create({
            'product_id': self.product_id.id,
            # 'product_qty': 1,  # Default to 1, can be changed
            # 'product_uom': self.product_uom_id.id,
            'production_id': self.id,
            # 'location_id': self.location_src_id.id,
            # 'location_dest_id': self.location_dest_id.id,
            # 'partner_id': self.partner_id.id if self.partner_id else False,
            # 'name': f"Repair for {self.name}",
            # 'invoice_method': 'none',  # Change as needed
        })

        # Open the repair order
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'repair.order',
            'view_mode': 'form',
            'res_id': repair.id,
            'target': 'current',
            'context': {'default_production_id': self.id},
        }

    def action_create_budget_store_requisition(self):
        self.action_assign()

        RequisitionMaster = self.env['requisition.master']
        # RequisitionLine = self.env['requisition.product.service']

        for production in self:
            product_lines = []

            for move in production.move_raw_ids.filtered(lambda m: m.product_id.type in ['consu']):
                product = move.product_id

                # Get forecasted availability specifically from the production's source location
                product_with_location = product.with_context(
                    location=production.location_src_id.id,
                    compute_child=False
                )

                # Calculate available quantity at the specific source location
                available_qty = product_with_location.qty_available

                # Get incoming quantities to this location
                incoming_qty = product_with_location.incoming_qty

                # Get outgoing quantities from this location
                outgoing_qty = product_with_location.outgoing_qty


                # Calculate required quantity for this specific move line
                move_qty_required = move.product_uom_qty

                # Calculate forecasted availability at source location

                # forecasted_qty_at_source = available_qty + incoming_qty - outgoing_qty
                forecasted_qty_at_source = move_qty_required - max(0, move.quantity)

                # Calculate shortage for this specific move line
                if forecasted_qty_at_source < move_qty_required:
                    # Only request the shortage for this move, not the total shortage at location
                    # required_qty = move_qty_required - max(0, forecasted_qty_at_source)
                    required_qty = forecasted_qty_at_source
                    if required_qty <= 0:
                        raise UserError(
                            _("All required raw materials are available at the source location. No requisition necessary."))

                    product_lines.append((0, 0, {
                        'product_id': product.id,
                        'mo_origin': production.name,
                        'product_qty': required_qty,
                        'product_uom_id': move.product_uom.id,
                    }))

                    production.is_sr_created = True


                # Reduce available quantity for subsequent moves of same product
                forecasted_qty_at_source = max(0, forecasted_qty_at_source - move_qty_required)

            if not product_lines:
                raise UserError(_("All required raw materials are available at the source location. No requisition necessary."))

            requisition = RequisitionMaster.create({
                'requisition_type': 'use',
                'mo_origin': production.name,
                'project_id': production.project_id.id if production.project_id else False,
                'product_service_req_id': product_lines,
                'company_id': production.company_id.id,
                'requesting_warehouse': production.warehouse_id.id if production.warehouse_id else False,
                'location_id': production.location_src_id.id if production.location_src_id else False,

                # Add any other necessary fields: requester, warehouse, etc.
            })
            requisition._compute_get_budget_domain()

            # Optionally link back to MRP
            # production.write({'store_requisition_id': requisition.id})

            return {
                # 'name': _('Store Requisition'),
                'view_mode': 'form',
                'res_model': 'requisition.master',
                'type': 'ir.actions.act_window',
                'res_id': requisition.id,
            }

    def action_view_repairs(self):
        self.ensure_one()
        action = self.env.ref('repair.action_repair_order_tree').read()[0]
        action['domain'] = [('production_id', '=', self.id)]
        action['context'] = {'default_production_id': self.id}
        return action

    def _post_inventory(self, cancel_backorder=False):
        res = super(MrpProduction, self)._post_inventory(cancel_backorder=cancel_backorder)

        for production in self:
            if production.state == 'done':
                try:
                    self._prepare_post_production_transfer(production)
                except Exception as e:
                    raise UserError(_("Failed to create post-production transfer: %s", str(e)))

        return res

    def _prepare_post_production_transfer(self, production):
        """Create transfer from post-production to same warehouse's stock"""
        StockPicking = self.env['stock.picking']

        # Get the warehouse's main stock location (same warehouse as production)
        stock_location = production.location_dest_id.warehouse_id.lot_stock_id
        if not stock_location:
            raise UserError(_("No stock location found for production warehouse"))

        # Check if transfer already exists
        existing_transfer = StockPicking.search([
            ('group_id', '=', production.procurement_group_id.id),
            ('origin', '=', production.name),
            ('location_id', '=', production.location_dest_id.id),
            ('location_dest_id', '=', stock_location.id),
            ('state', 'not in', ['done', 'cancel'])
        ], limit=1)

        if existing_transfer:
            return existing_transfer

        # Get internal transfer picking type for this warehouse
        picking_type = self.env['stock.picking.type'].search([
            ('code', '=', 'internal'),
            ('warehouse_id', '=', production.picking_type_id.warehouse_id.id)
        ], limit=1)

        if not picking_type:
            raise UserError(_("No internal transfer operation type found for this warehouse"))

        # Get actual quantity from finished moves
        finished_move = production.move_finished_ids.filtered(
            lambda m: m.product_id == production.product_id and m.state == 'done'
        )
        product_qty = finished_move.quantity if finished_move else production.product_qty

        # Prepare transfer
        move_vals = {
            'name': production.name,
            'product_id': production.product_id.id,
            'product_uom_qty': product_qty,
            'product_uom': production.product_uom_id.id,
            'location_id': production.location_dest_id.id,  # Post-production
            'location_dest_id': stock_location.id,  # Same warehouse's stock
            'picking_type_id': picking_type.id,
            'group_id': production.procurement_group_id.id,
            'origin': production.name,
        }

        picking = StockPicking.create({
            'picking_type_id': picking_type.id,
            'location_id': production.location_dest_id.id,
            'location_dest_id': stock_location.id,
            'origin': production.name,
            'move_ids_without_package': [(0, 0, move_vals)],
            'group_id': production.procurement_group_id.id,
            'project_id': production.project_id.id,
        })

        picking.action_confirm()
        picking.action_assign()

        return picking

    def _should_skip_transfer(self, production):
        """Check if we should skip transfer creation for this MO"""
        # Skip if this is a parent MO for serial products (has child MOs)
        if production.product_tracking == 'serial' and production.backorder_ids:
            return True

        # Skip if this MO was created as a backorder for serial production
        if production.origin and 'serial' in production.origin.lower():
            return True

        return False

    def button_mark_done(self):
        """Ensure transfer is created before completion"""
        for order in self:
            # Skip transfer creation for parent MOs of serial products
            if not self._should_skip_transfer(order):
                try:
                    self._prepare_post_production_transfer(order)
                except Exception as e:
                    # For button_mark_done, we should raise error to prevent completion
                    raise UserError(_("Failed to create post-production transfer: %s") % str(e))

        return super(MrpProduction, self).button_mark_done()

    # def button_mark_done(self):
    #     """Ensure transfer is created before completion"""
    #     for order in self:
    #         try:
    #             self._prepare_post_production_transfer(order)
    #         except Exception as e:
    #             raise UserError(_("Failed to create post-production transfer: %s") % str(e))
    #
    #     return super(MrpProduction, self).button_mark_done()
    def action_reset_to_draft(self):
        """Reset manufacturing order from cancelled state to draft"""
        for record in self:
            if record.state != 'cancel':
                raise UserError(_('Only cancelled manufacturing orders can be reset to draft.'))

            # Reset the MO to draft state
            record.write({
                'state': 'draft',
                'is_locked': False
            })

            # Reset related stock moves
            if record.move_raw_ids:
                record.move_raw_ids.write({'state': 'draft'})
            if record.move_finished_ids:
                record.move_finished_ids.write({'state': 'draft'})

        return True
class InheritMasterRequisitionLine(models.Model):
    _inherit = 'requisition.product.service'

    mo_origin = fields.Char(string='MO Reference', copy=False, readonly=True)

class InheritMasterRequisition(models.Model):
    _inherit = 'requisition.master'

    mo_origin = fields.Char(string='Manufacturing Order Ref', copy=False, readonly=True)

    def action_create_internal_transfer(self):
        res = super().action_create_internal_transfer()
        if isinstance(res, dict):
            ctx = res.get("context", {}) or {}
            ctx.update({
                "default_mo_origin_ref": True if self.mo_origin else False
            })
            res["context"] = ctx
        return res

class InheritStockPicking(models.Model):
    _inherit = 'stock.move'

    mo_origin_ref = fields.Boolean(string='From Manufacturing Order', default=False)

    def unlink(self):
        for move in self:
            if move.mo_origin_ref:
                raise UserError(_("You cannot delete this Move Line because it is linked to an MO Origin"))
        return super().unlink()

