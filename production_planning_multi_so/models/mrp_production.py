from odoo import models, fields


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    planning_id = fields.Many2one('production.planning', string='Production Planning')