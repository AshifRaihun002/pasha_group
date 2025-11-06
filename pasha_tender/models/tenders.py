from odoo import models, fields, api, _
from odoo.exceptions import UserError


class TendersList(models.Model):
    _name = 'tender.list'
    _description = 'Tenders'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='PE', tracking=True)
    pe_id = fields.Many2one('procuring.entity', string='PE Name', tracking=True)
    bid_package_no = fields.Char(string='BID Package', tracking=True)
    sub_package_no = fields.Char(string='Sub package No', tracking=True)
    description = fields.Char(string='Description of Goods (Old)', tracking=True)
    product_id = fields.Many2one('product.product', string='Description of Goods', tracking=True)
    capacity = fields.Char(string='Capacity', tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', tracking=True, related='product_id.uom_id', store=True)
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
    upcomming_tender_ids = fields.One2many('upcoming.tender', 'tender_list_id', string='Upcoming Tenders')
    upcoming_tender_count = fields.Integer(compute='_compute_upcoming_tender_count', string='Upcoming Tender Count', store=True)

    @api.depends('upcomming_tender_ids')
    def _compute_upcoming_tender_count(self):
        for rec in self:
            rec.upcoming_tender_count = len(rec.upcomming_tender_ids) if rec.upcomming_tender_ids else 0

    @api.depends('pe_id.name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.pe_id.name if rec.pe_id else ''

    def action_generate_upcoming_tender(self):
        ut_lines = []
        for tender in self:
            if tender.upcoming_tender_count > 0:
                raise UserError(_(f"Upcoming tender for the tender ***{tender.display_name}*** already generated."))

            ut_lines.append((0, 0, {
                # 'name': tender.name,
                'pe_id': tender.pe_id.id,
                'bid_package_no': tender.bid_package_no,
                'product_id': tender.product_id.id if tender.product_id else False,
                'capacity': tender.capacity,
                'sub_package_no': tender.sub_package_no,
                'quantity': tender.quantity,
                'uom_id': tender.uom_id.id,
                'estimated_unit_price': tender.estimated_unit_cost,
                'tender_list_id': tender.id,
            }))

        return {
            'type': 'ir.actions.act_window',
            'name': 'Upcoming Tender',
            'res_model': 'upcoming.tender.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_company_id': self.env.company.id,
                'default_ut_line_wizard_ids': ut_lines,
            }
        }