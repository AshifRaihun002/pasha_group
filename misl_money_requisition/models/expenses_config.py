from odoo import fields, models


class ExpenseConfig(models.Model):

    _name = 'expenses.config'
    # _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id desc'
    _description = 'This model is used for configuring expense types for related account.'

    name = fields.Char(string='Name')
    expense_type = fields.Selection([
        ('periodic', 'Periodic'),
        ('required', 'Required'),
        ('exceptional', 'Exceptional'),
    ], default='periodic', string='Expense Type')
    active = fields.Boolean(string='active', default=True)

class ResCompany(models.Model):
    _inherit = 'res.company'

    empl_journal_id = fields.Many2one(
        'account.journal',
        string="Employee Journal",)

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    empl_journal_id = fields.Many2one(related='company_id.empl_journal_id', readonly=False,
        company_dependent=True,
        help="Default journal used for employee money requisition records."
    )

