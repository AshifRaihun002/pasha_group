from odoo import models, fields, api, _
from odoo.exceptions import UserError


class LoanManagement(models.Model):
    _name = 'loan.management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _description = 'Loan Management'

    name = fields.Char(string='Name', readonly=True, copy=False, default='New')
    type = fields.Selection([
        ('term_loan', 'Term Loan'),
    ], string='Type', required=True, tracking=True)
    date = fields.Date(string='Date', tracking=True)
    journal_id = fields.Many2one('account.journal', string="Journal", tracking=True,
                                 domain="[('type', 'in', ['cash', 'bank'])]")
    account_id = fields.Many2one('account.account', string="Account", tracking=True,
                                 domain="[('account_type', '=', 'liability_payable')]")
    partner_id = fields.Many2one('res.partner', string="Person", tracking=True)
    loan_amount = fields.Float(string="Loan Amount", tracking=True)
    interest_rate = fields.Float(string="Interest Rate", tracking=True)
    loan_period = fields.Integer(string="Loan Period", tracking=True)
    loan_line_ids = fields.One2many('loan.management.line', 'loan_id', string='Loan Line')
    note = fields.Text(string="Remarks/Notes")
    company_id = fields.Many2one('res.company', string="Company", default=lambda self: self.env.company)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('post', 'Posted'),
        ('cancel', 'Cancel')
    ])

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('loan.management') or _('New')
        return super(LoanManagement, self).create(vals_list)


class LoanManagementLine(models.Model):
    _name = 'loan.management.line'
    _description = 'Loan Management Line'

    loan_id = fields.Many2one('loan.management', string="Loan Management", ondelete='cascade', index=True)
    date = fields.Date(string='Date', tracking=True)
    amount = fields.Float(string="Amount", tracking=True)
    interest = fields.Float(string="Interest", tracking=True)
