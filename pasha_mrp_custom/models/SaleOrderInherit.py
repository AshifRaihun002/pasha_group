from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrderInherit(models.Model):
    _inherit = 'sale.order'

    planning_ids = fields.One2many(
        'so.production.planning',
        'sale_order_id',
        string='Planning'
    )

    planning_count = fields.Integer(
        string='Planning Count',
        compute='_compute_planning_count'
    )

    def _compute_planning_count(self):
        for order in self:
            order.planning_count = len(order.planning_ids)

    def action_view_plannings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Plannings'),
            'res_model': 'so.production.planning',
            'view_mode': 'list,form',
            'domain': [('id', 'in', self.planning_ids.ids)],
            'context': {
                'default_sale_order_id': self.id,
            }
        }


    def action_create_planning(self):
        self.ensure_one()
        planning_vals = {
            'sale_order_id': self.id,
        }
        planning = self.env['so.production.planning'].create(planning_vals)

        planning._onchange_sale_order()
        return {
            'name': _('planning'),
            'type': 'ir.actions.act_window',
            'res_model': 'so.production.planning',
            'res_id': planning.id,
            'view_mode': 'form',
            'target': 'current',
        }
