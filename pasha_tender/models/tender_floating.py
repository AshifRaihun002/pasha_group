from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class TenderFloating(models.Model):
    _name = 'tender.floating'
    _description = 'Tender Floating Information'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Tender Name', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    pe_name = fields.Char(string='PE Name', required=True, tracking=True)
    bid_package_no = fields.Text(string='BID Package/Lot No/Sub package No/e-GP ID', tracking=True)
    product_id = fields.Many2one(comodel_name='product.product', string='Product', required=True, ondelete='restrict',
                                 tracking=True)
    uom_id = fields.Many2one('uom.uom', string='Unit of Measure', related='product_id.uom_id', store=True)
    quantity = fields.Float(string='Quantity', tracking=True)
    source_of_fund = fields.Char(string='Source of Fund', tracking=True)
    estimated_unit_cost = fields.Float(string='Estimated Unit Cost From APP/DPP/BOM', tracking=True)
    estimated_total_cost = fields.Float(string='Estimated Cost From APP/DPP/BOM', tracking=True)

    actual_est_unit_price = fields.Float(string='Actual Estimated Unit Price', tracking=True)
    actual_est_total_price = fields.Float(string='Actual Estimated Total Price', tracking=True)
    submission_datetime = fields.Datetime(string='Submission Date & Time', tracking=True)
    currency_id = fields.Many2one('res.currency', string='Currency', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('published', 'Published'),
        ('cancel', 'Cancel')
    ], default='draft', tracking=True)

    @api.onchange('quantity', 'estimated_unit_cost')
    def _onchange_estimated_total_cost(self):
        for rec in self:
            if rec.quantity and rec.estimated_unit_cost:
                rec.estimated_total_cost = rec.quantity * rec.estimated_unit_cost
            else:
                rec.estimated_total_cost = 0.0

    @api.onchange('quantity', 'actual_est_unit_price')
    def _onchange_actual_est_total_price(self):
        for rec in self:
            if rec.quantity and rec.actual_est_unit_price:
                rec.actual_est_total_price = rec.quantity * rec.actual_est_unit_price
            else:
                rec.actual_est_total_price = 0.0

    def action_publish(self):
        for tender in self:
            if tender.state != 'draft':
                raise ValidationError(_("Only draft tenders can be published."))
            tender.state = 'published'
            tender.message_post(body=_("Tender has been published."))

    def action_cancel(self):
        for tender in self:
            if tender.state not in ['draft', 'published']:
                raise ValidationError(_("Only draft or published tenders can be canceled."))
            tender.state = 'canceled'
            tender.message_post(body=_("Tender has been canceled."))

    def action_view_purchases(self):
        action = self.env.ref('pasha_tender.tender_floating_act_window').read()[0]
        action['domain'] = [('tender_id', '=', self.id)]
        return action