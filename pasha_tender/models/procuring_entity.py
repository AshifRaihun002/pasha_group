from odoo import models, fields, api, _


class ProcuringEntity(models.Model):
    _name = 'procuring.entity'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Procuring Entity'
    _rec_names_search = ['name', 'address', 'mobile', 'email']

    name = fields.Char(string='Name', required=True, tracking=True)
    address = fields.Text(string='Address', tracking=True)
    mobile = fields.Char(string='Mobile', tracking=True)
    email = fields.Char(string='Email', tracking=True)
