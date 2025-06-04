from odoo import models, fields, api, _


class NOAWizard(models.TransientModel):
    _name = "noa.wizard"
    _description = "Noa Wizard"

    tender_id = fields.Many2one('tender.floating', string='Tender')
    noa_date = fields.Date(string='NOA Date', default=fields.Date.today())
    noa_line_ids = fields.One2many('noa.line.wizard', 'noa_id', string='Noa Lines')

    def noa_confirm_button(self):
        for rec in self:
            rec.tender_id.noa_line_ids = [(0, 0, {
                'tender_id': rec.tender_id.id,
                'product_id': line.product_id.id,
                'noa_qty': line.noa_qty,
                'noa_price': line.noa_price
            }) for line in rec.noa_line_ids]
            rec.tender_id.state = 'is_won'
            rec.tender_id.noa_receive_date = fields.Date.context_today(self)
            rec.tender_id.final_qty = sum([line.noa_qty for line in rec.noa_line_ids])
            rec.tender_id.final_price = sum([line.noa_price for line in rec.noa_line_ids])
            rec.tender_id.message_post(body=_("Tender has been won!"))

class NOALineWizard(models.TransientModel):
    _name = "noa.line.wizard"
    _description = "Noa Line Wizard"

    noa_id = fields.Many2one('noa.wizard', string='Noa')
    tender_id = fields.Many2one('tender.floating', string='Tender')
    product_id = fields.Many2one('product.product', string='Product')
    noa_qty = fields.Float(string='Quantity')
    noa_price = fields.Float(string='Price')

