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

