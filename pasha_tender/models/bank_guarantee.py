from datetime import datetime
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class BankGuarantee(models.Model):
    _name = 'bank.guarantee'
    _description = 'Bank Guarantee for Tender'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char('Name', default="New", required=True)
    date = fields.Date(string='Date', tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    user_id = fields.Many2one(
        'res.users', string='Created By', default=lambda self: self.env.user, tracking=True)
    tender_id = fields.Many2one('tender.floating', required=True)
    pe_name = fields.Char(related='tender_id.pe_name')
    procuring_entity = fields.Char(string='Procuring Entity Name')
    guarantee_reference = fields.Char('Guarantee Reference')
    bank_id = fields.Many2one('res.bank', string='Bank Name')
    guarantee_period = fields.Integer('Guarantee Period (Days)')
    project_name = fields.Char('Project Name')
    expiry_date = fields.Date('Expiry Date')
    guarantee_amount = fields.Float('Guarantee Amount or Percentage')
    bg_extension = fields.Boolean('BG Extension Required')
    evaluated_loss_price = fields.Float('Total Evaluated Loss Capitalization Price')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('expired', 'Expired'),
        ('cancel', 'Cancel')
    ],
        default='draft',
        string='State',
        tracking=True
    )

    actual_est_total_price = fields.Float(string='Actual Estimated Total Price', tracking=True, compute='_compute_actual_est_total_price', store=True)
    margin_percentage = fields.Float(
        string='Margin Percentage', tracking=True,
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_margin_percentage')))
    margin_amount = fields.Float(string='Margin Amount', tracking=True)
    commission_percentage = fields.Float(string='Commission Percentage', tracking=True,
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_commission_percentage')))
    commission_amount = fields.Float(string='Commission Amount', tracking=True)
    vat_percentage = fields.Float(string='VAT Percentage', tracking=True,
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_vat_percentage')))
    vat_amount = fields.Float(string='VAT Amount', tracking=True)
    journal_id = fields.Many2one('account.journal', string='Journal')
    margin_debit_account_id = fields.Many2one('account.account', string='Margin Account')
    commission_debit_account_id = fields.Many2one('account.account', string='Commission Account')
    vat_debit_account_id = fields.Many2one('account.account', string='VAT Account')
    no_of_quarters = fields.Integer(string='Number of Quarters', default=1)
    total_bank_guarantee_amount = fields.Float(string='Total Bank Guarantee Amount', compute='_compute_total_bank_guarantee_amount', store=True)
    move_ids = fields.One2many('account.move', 'bank_guarantee_id', string='Account Moves')
    move_count = fields.Integer(string='Move Count', compute='_compute_move_count', store=True)

    @api.depends('move_ids')
    def _compute_move_count(self):
        for record in self:
            if record.move_ids:
                record.move_count = len(record.move_ids)
            else:
                record.move_count = 0

    def action_view_account_moves(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Account Moves',
            'view_mode': 'list,form',
            'res_model': 'account.move',
            'domain': [('bank_guarantee_id', '=', self.id)],
            'context': {'create': False, 'delete': False}
        }

    def action_account_move(self):
        self.ensure_one()
        if not self.margin_debit_account_id or not self.commission_debit_account_id or not self.vat_debit_account_id or not self.journal_id:
            raise ValidationError(_('Please set the debit accounts for margin, commission, and VAT and Journal!'))

        account_move = self.env['account.move'].create([{
            'journal_id': self.journal_id.id,
            'date': self.date or fields.Date.context_today(self),
            'ref': self.name,
            'bank_guarantee_id': self.id,
            'line_ids': [
                (0, 0, {
                    'account_id': self.margin_debit_account_id.id,
                    'debit': (self.margin_amount * self.no_of_quarters),
                    'credit': 0.0,
                    'name': 'Margin Debit',
                }),
                (0, 0, {
                    'account_id': self.commission_debit_account_id.id,
                    'debit': (self.commission_amount * self.no_of_quarters),
                    'credit': 0.0,
                    'name': 'Commission Debit',
                }),
                (0, 0, {
                    'account_id': self.vat_debit_account_id.id,
                    'debit': (self.vat_amount * self.no_of_quarters),
                    'credit': 0.0,
                    'name': 'VAT Debit',
                }),
                (0, 0, {
                    'account_id': self.journal_id.default_account_id.id,
                    'debit': 0.0,
                    'credit': self.total_bank_guarantee_amount,
                    'name': 'Account Credit',
                })
            ]
        }])
        account_move.sudo().action_post()
        self.move_ids = account_move.ids

    @api.depends('margin_amount', 'commission_amount', 'vat_amount', 'no_of_quarters')
    def _compute_total_bank_guarantee_amount(self):
        for rec in self:
            if rec.margin_amount or rec.commission_amount or rec.vat_amount or rec.no_of_quarters:
                rec.total_bank_guarantee_amount = (rec.margin_amount + rec.commission_amount + rec.vat_amount) * rec.no_of_quarters
            else:
                rec.total_bank_guarantee_amount = 0.0

    @api.onchange('tender_id')
    def _onchange_tender_id(self):
        config = self.env['ir.config_parameter'].sudo()
        margin_pct = float(config.get_param('pasha_tender.bg_margin_percentage', default='0.0'))
        commission_pct = float(config.get_param('pasha_tender.bg_commission_percentage', default='0.0'))
        vat_pct = float(config.get_param('pasha_tender.bg_vat_percentage', default='0.0'))
        bank_vat_pct = float(config.get_param('pasha_tender.bank_vat_percentage', default='0.0'))

        for rec in self:
            if rec.tender_id:
                rec.margin_amount = (rec.actual_est_total_price * margin_pct) / 100
                rec.commission_amount = (rec.actual_est_total_price * commission_pct) / 100
                bank_vat_amount = (rec.actual_est_total_price * bank_vat_pct) / 100
                rec.vat_amount = (bank_vat_amount * vat_pct) / 100
            else:
                rec.margin_amount = 0.0
                rec.commission_amount = 0.0
                rec.vat_amount = 0.0

    @api.depends('tender_id')
    def _compute_actual_est_total_price(self):
        for rec in self:
            if rec.tender_id:
                rec.actual_est_total_price = rec.tender_id.estimated_total_cost_price

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                vals['name'] = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
        return super(BankGuarantee, self).create(vals_list)


    def action_done(self):
        self.write({'state': 'confirm'})

    def action_cancel(self):
        self.write({'state': 'cancel'})