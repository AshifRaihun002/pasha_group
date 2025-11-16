from datetime import datetime, timedelta
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class BankGuarantee(models.Model):
    _name = 'bank.guarantee'
    _description = 'Bank Guarantee for Tender'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'

    name = fields.Char('Name', default="New", copy=False)
    date = fields.Date(string='Date', default=datetime.now(), tracking=True)
    company_id = fields.Many2one(
        'res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    user_id = fields.Many2one(
        'res.users', string='Created By', default=lambda self: self.env.user, tracking=True)
    tender_id = fields.Many2one('tender.floating', required=True, string='Tender',
                                domain="[('selection_state', '=', 'selected'), ('company_id', '=', company_id)]", tracking=True)
    pe_name = fields.Char(related='tender_id.pe_name', store=True, tracking=True)
    pe_id = fields.Many2one('procuring.entity', related='tender_id.pe_id', store=True, string='Procuring Entity', tracking=True)
    bid_package_no = fields.Char(related='tender_id.bid_package_no', string='Bid Package No.', store=True, tracking=True)
    guarantee_reference = fields.Char('Guarantee Reference', tracking=True)
    bank_id = fields.Many2one('res.bank', string='Bank Name', tracking=True)
    guarantee_period = fields.Integer('Guarantee Period (Days)', tracking=True)
    project_name = fields.Char('Project Name', tracking=True)
    expiry_date = fields.Date('Expiry Date', tracking=True, compute="_compute_expiry_date", store=True)
    guarantee_amount = fields.Float('Guarantee Amount or Percentage', tracking=True)
    bg_extension = fields.Boolean('BG Extension Required', tracking=True)
    evaluated_loss_price = fields.Float('Total Evaluated Loss Capitalization Price', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('confirm', 'Confirmed'),
        ('submitted', 'Submitted'),
        ('extended', 'Extended'),
        ('released', 'Released'),
        ('expired', 'Expired'),
        ('cancel', 'Cancel')
    ],
        default='draft',
        string='State',
        tracking=True
    )

    est_total_price = fields.Float(string='Bank Guarantee Amount', related='tender_id.bg_amount', tracking=True,
                                   store=True)
    margin_percentage = fields.Float(
        string='Margin Percentage', tracking=True,
        default=lambda self: float(
            self.env['ir.config_parameter'].sudo().get_param('pasha_tender.bg_margin_percentage')))
    margin_amount = fields.Float(string='Margin Amount', tracking=True)
    commission_percentage = fields.Float(string='Commission Percentage', tracking=True,
                                         default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
                                             'pasha_tender.bg_commission_percentage')))
    commission_amount = fields.Float(string='Commission Amount', tracking=True)
    vat_percentage = fields.Float(string='VAT Percentage', tracking=True,
                                  default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
                                      'pasha_tender.bg_vat_percentage')))
    vat_amount = fields.Float(string='VAT Amount', tracking=True)
    bangladesh_bank_vat_percentage = fields.Float(string='Bangladesh Bank VAT Percentage', tracking=True,
                                                  default=lambda self: float(
                                                      self.env['ir.config_parameter'].sudo().get_param(
                                                          'pasha_tender.bank_vat_percentage')))
    journal_id = fields.Many2one('account.journal', string='Journal', check_company=True, tracking=True)
    margin_debit_account_id = fields.Many2one('account.account', string='Margin Account', check_company=True, tracking=True)
    commission_debit_account_id = fields.Many2one('account.account', string='Commission Account', domain="[('account_type', '=', 'expense')]", check_company=True, tracking=True)
    vat_debit_account_id = fields.Many2one('account.account', string='VAT Account', domain="[('account_type', '=', 'expense')]", check_company=True, tracking=True)
    no_of_quarters = fields.Integer(string='Number of Quarters', default=1, tracking=True)
    total_bank_guarantee_amount = fields.Float(string='Total Bank Commission Amount', tracking=True)
    move_ids = fields.One2many('account.move', 'bank_guarantee_id', string='Account Moves')
    move_count = fields.Integer(string='Move Count', compute='_compute_move_count', store=True)
    extension_line_ids = fields.One2many('extension.history', 'bank_guarantee_id', string='Extension History')
    total_margin_amount = fields.Float(string='Total Margin Amount', compute='_compute_total_margin_amount')
    requisition_date = fields.Date(string='Requisition Date', default=fields.Date.context_today, tracking=True)
    bg_issue_date = fields.Date(string='BG Issue Date', default=fields.Date.context_today, tracking=True)


    @api.depends('guarantee_period', 'requisition_date')
    def _compute_expiry_date(self):
        for rec in self:
            if rec.requisition_date and rec.guarantee_period:
                rec.expiry_date = rec.requisition_date + timedelta(days=rec.guarantee_period - 1)

    def unlink(self):
        res = super(BankGuarantee, self).unlink()
        for rec in self:
            raise ValidationError(_('You can not delete this record!'))
        return res

    def _validate_percentage(self, field_name, value):
        if value < 0 or value > 100:
            raise ValidationError(_('%s must be between 0 and 100!') % self._fields[field_name].string)

    @api.onchange('margin_percentage', 'commission_percentage', 'vat_percentage')
    def _onchange_percentage_fields(self):
        for record in self:
            record._validate_percentage('margin_percentage', record.margin_percentage)
            record._validate_percentage('commission_percentage', record.commission_percentage)
            record._validate_percentage('vat_percentage', record.vat_percentage)

    @api.constrains('margin_percentage', 'commission_percentage', 'vat_percentage')
    def _check_percentage(self):
        for record in self:
            if record.margin_percentage < 0 or record.margin_percentage > 100:
                raise ValidationError(_('Margin Percentage must be between 0 and 100!'))
            if record.commission_percentage < 0 or record.commission_percentage > 100:
                raise ValidationError(_('Commission Percentage must be between 0 and 100!'))
            if record.vat_percentage < 0 or record.vat_percentage > 100:
                raise ValidationError(_('VAT Percentage must be between 0 and 100!'))


    @api.depends('extension_line_ids.extension_margin_amount', 'margin_amount')
    def _compute_total_margin_amount(self):
        for record in self:
            extension_margin_amount = sum(record.extension_line_ids.mapped('extension_margin_amount')) if record.extension_line_ids else 0
            main_margin = record.margin_amount
            if extension_margin_amount or main_margin:
                record.total_margin_amount = extension_margin_amount + main_margin
            else:
                record.total_margin_amount = 0

    def button_release_bg(self):
        self.ensure_one()
        if not self.margin_debit_account_id or not self.journal_id:
            raise ValidationError(_('Please set the debit accounts for margin, commission, and VAT and Journal!'))

        account_move = self.env['account.move'].create([{
            'journal_id': self.journal_id.id,
            'date': self.date or fields.Date.context_today(self),
            'ref': self.name,
            'bank_guarantee_id': self.id,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {
                    'name': 'Released Bank Guarantee Margin',
                    'account_id': self.margin_debit_account_id.id,
                    'debit': 0,
                    'credit': self.total_margin_amount,
                    'company_id': self.company_id.id
                }),
                (0, 0, {
                    'name': 'Released Bank Guarantee',
                    'account_id': self.journal_id.default_account_id.id,
                    'debit': self.total_margin_amount,
                    'credit': 0,
                    'company_id': self.company_id.id
                }),
            ],
        }])

        account_move.sudo().action_post()
        self.write({'state': 'released', 'move_ids': [(4, account_move.id)]})


    @api.constrains('no_of_quarters')
    def _check_no_of_quarters(self):
        for record in self:
            if record.no_of_quarters < 1:
                raise ValidationError(_('Number of Quarters must be equal to or greater than 1!'))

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

        if self.margin_amount <= 0 or self.commission_amount <= 0 or self.vat_amount <= 0:
            raise ValidationError(_('Margin, Commission, and VAT amounts must be greater than zero!'))

        account_move = self.env['account.move'].create([{
            'journal_id': self.journal_id.id,
            'date': self.date or fields.Date.context_today(self),
            'ref': self.name,
            'bank_guarantee_id': self.id,
            'company_id': self.company_id.id,
            'line_ids': [
                (0, 0, {
                    'account_id': self.margin_debit_account_id.id,
                    'debit': self.margin_amount ,
                    'credit': 0.0,
                    'name': 'Margin Debit',
                    'company_id': self.company_id.id
                }),
                (0, 0, {
                    'account_id': self.commission_debit_account_id.id,
                    'debit': self.commission_amount ,
                    'credit': 0.0,
                    'name': 'Commission Debit',
                    'company_id': self.company_id.id
                }),
                (0, 0, {
                    'account_id': self.vat_debit_account_id.id,
                    'debit': self.vat_amount ,
                    'credit': 0.0,
                    'name': 'VAT Debit',
                    'company_id': self.company_id.id
                }),
                (0, 0, {
                    'account_id': self.journal_id.default_account_id.id,
                    'debit': 0.0,
                    'credit': self.total_bank_guarantee_amount,
                    'name': 'Account Credit',
                    'company_id': self.company_id.id
                })
            ]
        }])
        account_move.sudo().action_post()
        self.write({'move_ids': [(4, account_move.id)]})
        self.state = 'submitted'

    # @api.depends('margin_amount', 'commission_amount', 'vat_amount', 'no_of_quarters')
    # def _compute_total_bank_guarantee_amount(self):
    #     for rec in self:
    #         if rec.margin_amount or rec.commission_amount or rec.vat_amount or rec.no_of_quarters:
    #             rec.total_bank_guarantee_amount = (rec.margin_amount + rec.commission_amount + rec.vat_amount) * rec.no_of_quarters
    #         else:
    #             rec.total_bank_guarantee_amount = 0.0

    @api.onchange('tender_id', 'no_of_quarters' , 'margin_percentage', 'commission_percentage', 'vat_percentage', 'bangladesh_bank_vat_percentage')
    def _onchange_tender_id(self):
        for rec in self:
            if rec.tender_id or rec.no_of_quarters or rec.margin_percentage or rec.commission_percentage or rec.vat_percentage or rec.bangladesh_bank_vat_percentage:
                rec.margin_amount = ((rec.est_total_price * rec.margin_percentage) / 100) * rec.no_of_quarters
                rec.commission_amount = ((rec.est_total_price * rec.commission_percentage) / 100) * rec.no_of_quarters
                bank_vat_amount = (rec.est_total_price * rec.bangladesh_bank_vat_percentage) / 100
                rec.vat_amount = ((bank_vat_amount * rec.vat_percentage) / 100) * rec.no_of_quarters
                rec.total_bank_guarantee_amount = rec.margin_amount + rec.commission_amount + rec.vat_amount
                rec.project_name = rec.tender_id.client_id.name
            else:
                rec.margin_amount = 0.0
                rec.commission_amount = 0.0
                rec.vat_amount = 0.0

    # @api.depends('tender_id')
    # def _compute_est_total_price(self):
    #     for rec in self:
    #         if rec.tender_id:
    #             rec.est_total_price = rec.tender_id.estimated_total_cost_price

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

    def action_open_extension_wizard(self):
        self.ensure_one()
        return {
            'name': _('Extend'),
            'type': 'ir.actions.act_window',
            'res_model': 'bg.extension.wizard',
            'view_mode': 'form',
            'view_type': 'form',
            'view_id': self.env.ref('pasha_tender.bg_extension_view').id,
            'target': 'new',
            'context': {
                'default_bank_guarantee_id': self.id,
                'default_company_id': self.company_id.id
            },
        }


class ExtensionHistory(models.Model):
    _name = 'extension.history'
    _description = 'Extension History'

    bank_guarantee_id = fields.Many2one('bank.guarantee', string='Bank Guarantee', required=True)
    tender_id = fields.Many2one('tender.floating', string='Tender', related='bank_guarantee_id.tender_id', store=True)
    actual_tender_amount = fields.Float(string='Actual BG Amount', related='tender_id.bg_amount',
                                        store=True)
    extension_date = fields.Date(string='Date', required=True)
    extension_expiry_date = fields.Date(string='Expiry Date')
    extension_amount = fields.Float(string='Amount', required=True)
    no_of_quarters = fields.Integer(string='No of Quarters', required=True, default=1)
    extension_reason = fields.Text(string='Reason')
    extension_margin = fields.Float(string='Margin (%)')
    extension_commission = fields.Float(string='Commission (%)')
    extension_vat = fields.Float(string='VAT (%)')
    extension_margin_amount = fields.Float(string='Margin Amount')
    extension_commission_amount = fields.Float(string='Commission Amount')
    extension_vat_amount = fields.Float(string='VAT Amount')

    @api.constrains('no_of_quarters')
    def _check_no_of_quarters(self):
        for record in self:
            if record.no_of_quarters < 1:
                raise ValidationError(_('Number of Quarters must be equal to or greater than 1!'))
