from odoo import models, fields


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    # Related field to access audited status from account.move
    audited = fields.Boolean(
        string='Audited',
        related='move_id.audited',
        store=True,
        readonly=True,
        help="Indicates if the journal entry this line belongs to has been audited."
    )

