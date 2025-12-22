from odoo import models, fields, api, _

class PfConfig(models.Model):
    _name = 'pf.config'

    name = fields.Char(string='Name', required=True)
    company_id = fields.Many2one('res.company', string="Company")
    slab_ids = fields.One2many('pf.slab', 'pf_config_id', string="Slabs")


class PfSlab(models.Model):
    _name = 'pf.slab'

    pf_config_id = fields.Many2one('pf.config', string="PF Configuration", required=True)
    from_month = fields.Integer(string='From Month', required=True)
    to_month = fields.Integer(string='To Month', required=True)
    percentage = fields.Float(string="Percentage(%)", required=True)
    continued = fields.Boolean(string='Continued')