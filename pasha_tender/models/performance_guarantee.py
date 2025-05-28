from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class PerformanceGuarantee(models.Model):
    _name = 'performance.guarantee'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Performance Guarantee'
    _order = 'id desc'

    name = fields.Char('Name', default="New", required=True)
    date = fields.Date(string='Date', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    user_id = fields.Many2one(
        'res.users', string='Created By', default=lambda self: self.env.user, tracking=True)
    tender_id = fields.Many2one('tender.floating', required=True)
    pe_name = fields.Char(related='tender_id.pe_name')
    bank_id = fields.Many2one('res.bank', string='Bank Name')
    expiry_date = fields.Date('Expiry Date')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('paid', 'Paid'),
        ('extended', 'Extended'),
        ('expired', 'Expired'),
        ('cancel', 'Cancel')
    ],
        default='draft',
        string='State',
        tracking=True
    )
    tender_total_price = fields.Float(string='Tender Actual Price', tracking=True,
                                   related='tender_id.actual_est_total_price', store=True)
    margin_percentage = fields.Float(
        string='Margin Percentage', tracking=True,
        default=lambda self: float(
            self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_margin_percentage')))
    margin_amount = fields.Float(string='Margin Amount', tracking=True, compute='_compute_margin_amount', store=True)
    commission_percentage = fields.Float(string='Commission Percentage', tracking=True,
                                         default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
                                             'pasha_tender.bg_commission_percentage')))
    commission_amount = fields.Float(string='Commission Amount', tracking=True, compute='_compute_margin_amount', store=True)
    vat_percentage = fields.Float(string='VAT Percentage', tracking=True,
                                  default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
                                      'pasha_tender.bg_vat_percentage')))
    vat_amount = fields.Float(string='VAT Amount', tracking=True, compute='_compute_margin_amount', store=True)
    bangladesh_bank_vat_percentage = fields.Float(string='Bangladesh Bank VAT Percentage', tracking=True,
                                                  default=lambda self: float(
                                                      self.env['ir.config_parameter'].sudo().get_param(
                                                          'pasha_tender.bank_vat_percentage')))
    journal_id = fields.Many2one('account.journal', string='Journal')
    margin_debit_account_id = fields.Many2one('account.account', string='Margin Account')
    commission_debit_account_id = fields.Many2one('account.account', string='Commission Account',
                                                  domain="[('account_type', '=', 'expense')]")
    vat_debit_account_id = fields.Many2one('account.account', string='VAT Account',
                                           domain="[('account_type', '=', 'expense')]")
    no_of_quarters = fields.Integer(string='Number of Quarters', default=1)
    total_performance_guarantee_amount = fields.Float(string='Total Performance Guarantee Amount', compute='_compute_total_amount', store=True)
    move_ids = fields.One2many('account.move', 'performance_guarantee_id', string='Account Moves')
    move_count = fields.Integer(string='Move Count', compute='_compute_move_count', store=True)
    pg_extension_line_ids = fields.One2many('pg.extension.history', 'performance_guarantee_id', string='Extension History')

    @api.constrains('no_of_quarters')
    def _check_no_of_quarters(self):
        for record in self:
            if record.no_of_quarters < 1:
                raise ValidationError(_('Number of Quarters must be equal to or greater than 1!'))

    @api.depends('margin_percentage', 'commission_percentage', 'vat_percentage', 'bangladesh_bank_vat_percentage', 'no_of_quarters')
    def _compute_margin_amount(self):
        for rec in self:
            if rec.margin_percentage or rec.commission_percentage or rec.vat_percentage or rec.bangladesh_bank_vat_percentage or rec.no_of_quarters:
                rec.margin_amount = ((rec.tender_total_price * rec.margin_percentage) / 100) * rec.no_of_quarters
                rec.commission_amount = ((rec.tender_total_price * rec.commission_percentage) / 100) * rec.no_of_quarters
                bank_vat_amount = (rec.tender_total_price * rec.bangladesh_bank_vat_percentage) / 100
                rec.vat_amount = ((bank_vat_amount * rec.vat_percentage) / 100) * rec.no_of_quarters
            else:
                rec.margin_amount = 0.0
                rec.commission_amount = 0.0
                rec.vat_amount = 0.0

    @api.depends('margin_amount', 'commission_amount', 'vat_amount')
    def _compute_total_amount(self):
        for rec in self:
            if rec.margin_amount or rec.commission_amount or rec.vat_amount:
                rec.total_performance_guarantee_amount = rec.margin_amount + rec.commission_amount + rec.vat_amount
            else:
                rec.total_performance_guarantee_amount = 0.0




class PGExtensionHistory(models.Model):
    _name = 'pg.extension.history'
    _description = 'Extension History'

    performance_guarantee_id = fields.Many2one('performance.guarantee', string='Performance Guarantee')
    tender_id = fields.Many2one('tender.floating', string='Tender', related='performance_guarantee_id.tender_id', store=True)
    actual_tender_amount = fields.Float(string='Actual Tender Amount', related='tender_id.actual_est_total_price',
                                        store=True)
    extension_date = fields.Date(string='PG Extension Date', required=True)
    extension_amount = fields.Float(string='PG Extension Amount', required=True)
    no_of_quarters = fields.Integer(string='No of Quarters', required=True, default=1)
    extension_reason = fields.Text(string='PG Extension Reason')
    extension_margin = fields.Float(string='PG Extension Margin (%)')
    extension_commission = fields.Float(string='PG Extension Commission (%)')
    extension_vat = fields.Float(string='PG Extension VAT (%)')
    extension_margin_amount = fields.Float(string='PG Extension Margin Amount')
    extension_commission_amount = fields.Float(string='PG Extension Commission Amount')
    extension_vat_amount = fields.Float(string='PG Extension VAT Amount')
