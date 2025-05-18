from odoo import fields, models, api


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    tender_product = fields.Many2one(
        'product.template',
        string='Tender Product',
        company_dependent=True
    )

    @api.model
    def get_values(self):
       res = super(ResConfigSettings, self).get_values()
       company = self.env.company
       params = self.env['ir.config_parameter'].sudo()
       tender_product_id = params.get_param( f'tender_product_{company.id}', default=False)
       res.update(
            tender_product=int(tender_product_id) if tender_product_id else False
          )
       return res

    def set_values(self):
       super(ResConfigSettings, self).set_values()
       company = self.env.company
       self.env['ir.config_parameter'].sudo().set_param(
          f'tender_product_{company.id}',
          self.tender_product.id if self.tender_product else False
       )
