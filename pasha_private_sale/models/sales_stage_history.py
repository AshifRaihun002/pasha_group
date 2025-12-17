# -*- coding: utf-8 -*-
from odoo import fields, models


class SalesStageHistory(models.Model):
    _name = 'sales.stage.history'
    _description = 'Sales Stage Approval History'
    _order = 'approve_date desc, id desc'
    _rec_name = 'stage_id'

    sale_order_id = fields.Many2one('sale.order', string='Sale Order', required=True, ondelete='cascade', index=True)
    stage_id = fields.Many2one('sales.stage', string='Stage', required=True, readonly=True,ondelete='cascade')
    previous_stage_id = fields.Many2one('sales.stage', string='Previous Stage', readonly=True)
    approved_by = fields.Many2one('res.users', string='Approved By', required=True, readonly=True, default=lambda self: self.env.user)
    approve_date = fields.Datetime(string='Approval Date', required=True, readonly=True, default=fields.Datetime.now)
    notes = fields.Text(string='Notes', help="Additional notes or comments for this stage approval")

    _sql_constraints = [
        ('unique_stage_approval', 'unique(sale_order_id, stage_id, approve_date)',
         'A stage approval record already exists for this sale order and stage!')
    ]

