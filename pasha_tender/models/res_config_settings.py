from odoo import fields, models, api


class ResCompany(models.Model):
    _inherit = "res.company"

    tender_product_id = fields.Many2one(
        'product.template',
        string='Tender Product'
    )

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tender_product_id = fields.Many2one(comodel_name="product.template",
                                        related="company_id.tender_product_id",
                                        string="Tender Product", readonly=False)
