from odoo import fields, models, api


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

class HrExpense(models.Model):
    _inherit = 'hr.expense'

    expense_sequence = fields.Char('Expense Sequence', copy=False, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        # Get sequence for each record being created
        for vals in vals_list:
            sequence = self.env['ir.sequence'].next_by_code('hr.expense.sequence')
            # Set the sequence as the record's name and in the custom field
            # vals['name'] = sequence or '/'
            vals['expense_sequence'] = sequence or '/'
        
        return super(HrExpense, self).create(vals_list)

