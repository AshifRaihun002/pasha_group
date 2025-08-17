from odoo import models, fields, api

class RepairOrder(models.Model):
    _inherit = 'repair.order'

    project_id = fields.Many2one('project.project', string='Project', copy=True)
