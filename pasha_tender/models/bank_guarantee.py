from datetime import datetime
from odoo import models, fields, api, _


class BankGuarantee(models.Model):
    _name = 'bank.guarantee'
    _description = 'Bank Guarantee for Tender'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char('Name', default="New", required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, tracking=True)
    user_id = fields.Many2one('res.users', string='Created By', default=lambda self: self.env.user,
                                   tracking=True)
    tender_id = fields.Many2one('tender.floating', string='Tender Reference', required=True)
    tender_purchase_id = fields.Many2one('tender.purchase', string='Purchase Reference', required=True)
    reference = fields.Char(string='Tender Reference', related='tender_id.bid_package_no')
    pe_name = fields.Char(string='Procuring Entity Name', related='tender_id.pe_name')
    procuring_entity = fields.Char('Procuring Entity Name')
    guarantee_reference = fields.Char('Guarantee Reference')
    bank_id = fields.Many2one('res.bank', string='Bank Name')
    guarantee_period = fields.Integer('Guarantee Period (Days)')
    project_name = fields.Char('Project Name')
    expiry_date = fields.Date('Expiry Date')
    guarantee_amount = fields.Float('Guarantee Amount or Percentage')
    # currency_id = fields.Many2one('res.currency', related='tender_id.currency_id')
    bg_extension = fields.Boolean('BG Extension Required')
    evaluated_loss_price = fields.Float('Total Evaluated Loss Capitalization Price')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('expired', 'Expired'),
        ('cancel', 'Cancel')
    ],
        default='draft',
        string='State',
        tracking=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _("New")) == _("New"):
                requested_date = datetime.today().date()
                vals['name'] = self.env['ir.sequence'].next_by_code(self._name, requested_date) or '/'
        return super(BankGuarantee, self).create(vals_list)


    def action_done(self):
        self.write({'state': 'approved'})

    def action_cancel(self):
        self.write({'state': 'cancel'})