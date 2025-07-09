from openpyxl.styles.builtins import total

from odoo import models, fields, api

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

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

    def _compute_repair_order_count(self):
        for mo in self:
            mo.repair_order_count = len(mo.repair_order_ids)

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
        pass

    def action_view_repairs(self):
        self.ensure_one()
        action = self.env.ref('repair.action_repair_order_tree').read()[0]
        action['domain'] = [('production_id', '=', self.id)]
        action['context'] = {'default_production_id': self.id}
        return action