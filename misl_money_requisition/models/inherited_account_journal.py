
from odoo import api,models,fields,_

class InheritedAccountJournal(models.Model):
    _inherit = 'account.journal'

    is_cash_purchase = fields.Boolean(string="Is Cash Purchase", default=False)

