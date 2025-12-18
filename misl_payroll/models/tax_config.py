from odoo import models, fields, api, _

class TaxConfig(models.Model):
    _name = 'tax.config'

    name = fields.Char(string='Name', required=True)
    company_id = fields.Many2one('res.company', string="Company")
    group = fields.Selection([('male','Male'),
                               ('female','Female'),
                               ('other','Other')], string="Group")
    slab_ids = fields.One2many('tax.slab', 'tax_config_id', string="Slabs")
    limit = fields.Float(string="Limit")


class TaxSlab(models.Model):
    _name = 'tax.slab'

    tax_config_id = fields.Many2one('tax.config', string="Tax Configuration", required=True)
    from_amount = fields.Integer(string='From Amount', required=True)
    to_amount = fields.Integer(string='To Amount', required=True)
    percentage = fields.Float(string="Percentage(%)", required=True)
    continued = fields.Boolean(string='Continued')