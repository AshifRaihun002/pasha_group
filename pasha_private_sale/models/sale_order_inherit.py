from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    project_id = fields.Many2one('project.project', string='Project')
    contact_number = fields.Char(related='partner_id.phone', string='Contact Number', readonly=True)
    is_private_sale = fields.Boolean(string='Is Private Sale')
    is_tender_sale = fields.Boolean(string='Is Tender Sale')
    tender_reference = fields.Char(string='Tender Reference')
    is_outside_manufacture = fields.Boolean(string='Is Outside Manufacture')
    name_of_outside_manufacture = fields.Char(string='Name of Outside Manufacture')
