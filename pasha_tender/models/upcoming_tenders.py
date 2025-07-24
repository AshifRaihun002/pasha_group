from odoo import models, fields, api, _


class ComingTenders(models.Model):
    _name = 'upcoming.tender'
    _description = 'UpComing Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='PE', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    submission_datetime = fields.Datetime(string='Submission Date & Time', tracking=True)
    description = fields.Char(string='Description of Item', tracking=True)
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='restrict')
    quantity = fields.Float(string='Quantity', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    bg_amount = fields.Float(string='Bank Guarantee Amount', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    estimated_unit_price = fields.Float(string='Estd. Unit Price (BDT)', tracking=True)
    estimated_total_price = fields.Float(string='Estimated Total Price (BDT)', tracking=True)
    pre_bid_meeting_datetime = fields.Datetime(string='Pre-bid Meeting Date & Time', tracking=True)
    tender_list_id = fields.Many2one('tender.list', string='Tender List', tracking=True)
