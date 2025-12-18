from odoo import api, fields, models, _
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from odoo.exceptions import ValidationError, UserError

class BankBranch(models.Model):
    _name = 'res.bank.branch'
    _description = 'Bank Branch'
    _order = 'name'
    _rec_names_search = ['name', 'code']

    name = fields.Char(required=True)
    code = fields.Char('Branch Code', help='Internal / SWIFT / routing etc.')
    bank_id = fields.Many2one(
        'res.bank',
        string='Bank',
        required=True,
        ondelete='cascade',
    )

    # Address (copied from res.bank so you can store different locations)
    street = fields.Char()
    street2 = fields.Char()
    zip = fields.Char()
    city = fields.Char()
    state_id = fields.Many2one(
        'res.country.state',
        string='Fed. State',
        domain="[('country_id', '=?', country_id)]",
    )
    country_id = fields.Many2one('res.country')
    country_code = fields.Char(related='country_id.code', string='Country Code')

    email = fields.Char()
    phone = fields.Char()
    active = fields.Boolean(default=True)

    # optional: inherit bank BIC for reference only
    bic = fields.Char(related='bank_id.bic', readonly=True, store=False)

    # ------------------------------------------------------------------
    # Helpers: nicer display name + quick search exactly like res.bank
    # ------------------------------------------------------------------
    @api.depends('name', 'code', 'bank_id')
    def _compute_display_name(self):
        for branch in self:
            parts = [branch.bank_id.name or '', branch.name or '']
            if branch.code:
                parts[-1] += ' - %s' % branch.code
            branch.display_name = ' / '.join(filter(None, parts))

    @api.model
    def _search_display_name(self, operator, value):
        if operator in ('ilike', 'not ilike') and value:
            dom = ['|',
                   ('code', '=ilike', value + '%'),
                   ('name', 'ilike', value)]
            if operator == 'not ilike':
                dom = ['!', *dom]
            return dom
        return super()._search_display_name(operator, value)

    # keep country ↔ state in sync
    @api.onchange('country_id')
    def _onchange_country_id(self):
        if self.country_id and self.country_id != self.state_id.country_id:
            self.state_id = False

    @api.onchange('state_id')
    def _onchange_state(self):
        if self.state_id.country_id:
            self.country_id = self.state_id.country_id


