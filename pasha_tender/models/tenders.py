from odoo import models, fields, api, _


class TendersList(models.Model):
    _name = 'tender.list'
    _description = 'Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    pe_name = fields.Char(string='PE', tracking=True)
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    sub_package_no = fields.Char(string='Sub package No', tracking=True)
    description = fields.Char(string='Description of Goods', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', tracking=True)
    quantity = fields.Float(string='Qty', tracking=True)
    estimated_unit_cost = fields.Float(string='Estd. Cost in BDT', tracking=True)
    procurement_method = fields.Selection([
        ('nct', 'National Competitive Tender'),
        ('ict', 'International Competitive Tender'),
    ], string='Procurement Method', default='nct', tracking=True)
    tender_opening_date = fields.Date(string='Tender Opening Date')
    remarks = fields.Selection([
        ('floated', 'Floated'),
        ('not_floated_yet', 'Not Floated Yet'),
        ('will_be_re_tender', 'Will be re-tender'),
    ], default='not_floated_yet', string='Remarks', tracking=True)
