from odoo import models, fields, api, _

class BonusConfig(models.Model):
    _name = 'bonus.config'

    name = fields.Char(string='Name', required=True)
    bonus_type = fields.Selection([('percentage','Percentage of Wage'),
                                ('per_day','Salary Per Day')])
    company_id = fields.Many2one('res.company', string="Company")

    slab_ids = fields.One2many('bonus.slab', 'bonus_config_id', string="Slabs")


class BonusSlab(models.Model):
    _name = 'bonus.slab'

    bonus_config_id = fields.Many2one('bonus.config', string="Bonus Configuration", required=True)
    from_month = fields.Integer(string='From Month', required=True)
    to_month = fields.Integer(string='To Month', required=True)
    percentage = fields.Float(string="Percentage(%)", required=True)
    continued = fields.Boolean(string='Continued')