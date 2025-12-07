from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError


class TenderOpening(models.Model):
    _name = 'tender.opening.status'
    _description = 'Tender Opening Status'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char(string='Package No/PE')
    pe_id = fields.Many2one('procuring.entity', string='Procuring Entity')
    capacity = fields.Char(string='Capacity')
    quantity = fields.Float(string='Quantity', tracking=True, related='tender_opening_id.total_quantity', store=True)
    avg_elec_sell_price = fields.Float(string='Avg. Elec. Sell. Price', tracking=True,
                                       related='tender_opening_id.avg_elec_sell_price', store=True)
    actual_est_total_price = fields.Float(string='Actual Estimated Total Price', tracking=True,
                                          related='tender_opening_id.actual_est_total_price', store=True)
    opening_date = fields.Date(string='Opening Date')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    status_decision = fields.Selection([
        ('contract_sign_done', 'Contract Sign Done'),
        ('delivery_done', 'Delivery Done'),
        ('tec_done', 'TEC Done'),
        ('get_noa', 'Get NOA'),
        ('evaluation_on_going', 'Evaluation on going'),
    ], default='evaluation_on_going', string='Status')
    remarks = fields.Text(string='Remarks')
    convenor = fields.Char( string='Convenor')
    other_committee_member = fields.Text( string='Other Committee Member')
    tender_opening_status_line_ids = fields.One2many('tender.opening.status.line', 'tender_opening_status_id', string='Tender Opening Lines')
    is_retendered = fields.Boolean(string='Is Retendered', default=False)
    tender_id = fields.Many2one('tender.floating', string='Tender')
    tender_opening_id = fields.Many2one('tender.opening', string='Tender Opening', ondelete='cascade')
    type = fields.Selection(related='tender_opening_id.type', store=True, string='Type')
    bid_package_no = fields.Char(related='tender_opening_id.bid_package_no', store=True, string='Bid Package')
    tender_opening_line_ids = fields.One2many('tender.opening.line', 'tender_opening_status_id', string='Tender Opening List')


    @api.depends('pe_id.name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = rec.pe_id.name or ''

    def button_re_tender(self):
        self.ensure_one()
        tender_list = self.env['tender.list'].sudo().create({
            'pe_id': self.pe_id.id,
            'remarks': 'will_be_re_tender',
        })

        if tender_list:
            self.is_retendered = True
            self.message_post(body=_(f"This opening has been re-tendered. Ref: {tender_list.name}"))
            tender_list.message_post(body=_(f"This tender has been re-tendered from: {self.name}"))


class TenderOpeningLine(models.Model):
    _name = 'tender.opening.status.line'
    _description = 'Tender Opening Status Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'position asc'

    tender_opening_status_id = fields.Many2one('tender.opening.status', string='Tender Opening Status')
    bidder_id = fields.Many2one('res.partner', string='Bidder')
    product_id = fields.Many2one(comodel_name='product.product', string='Product', ondelete='restrict')
    quoted_price = fields.Float(string='Total Bid Price', default=0.0)
    unit_price = fields.Float(string='Unit Price', default=0.0)
    position = fields.Float(string='Position', compute='_compute_position', store=True)
    total_evaluated_loss_capital_price = fields.Float(string='Total Evaluated Loss Capital Price', default=0.0)
    estimated_amount = fields.Float(string='Estimated Amount')
    difference = fields.Float(string='Difference in %(+/-)')
    selection_state = fields.Selection([
        ('selected', 'Selected'),
        ('not_selected', 'Not Selected'),
    ], string='Selection Status', tracking=True)

    @api.depends('tender_opening_status_id.tender_opening_status_line_ids.quoted_price')
    def _compute_position(self):
        for record in self.mapped('tender_opening_status_id'):
            lines = record.tender_opening_status_line_ids.filtered(lambda l: l.quoted_price is not None)
            sorted_lines = lines.sorted(key=lambda l: l.quoted_price)
            for idx, line in enumerate(sorted_lines, start=1):
                line.position = idx

    @api.onchange('quoted_price', 'estimated_amount', 'tender_opening_status_id.quantity')
    def _onchange_quoted_price(self):
        try:
            for rec in self:
                if rec.tender_opening_status_id.quantity and rec.tender_opening_status_id.quantity != 0:
                    rec.unit_price = rec.quoted_price / rec.tender_opening_status_id.quantity
                else:
                    rec.unit_price = 0.0

                if rec.estimated_amount and rec.estimated_amount != 0:
                    rec.difference = ((rec.quoted_price - rec.estimated_amount) / rec.estimated_amount) * 100
                else:
                    rec.difference = 0.0
        except ZeroDivisionError as e:
            raise ValidationError(f"Total Quantity cannot be zero. {e}")

