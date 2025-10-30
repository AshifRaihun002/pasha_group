
from odoo import api,models,fields,_

class InheritedAccountJournal(models.Model):
    _inherit = 'account.journal'

    is_local_purchase = fields.Boolean(string="Is Local Purchase", default=False)
    is_adjustable_with_iou = fields.Boolean(string="Is Adjustable With IOU", default=False)

    acc_voucher_type = fields.Selection([
        ('bank_receipt_voucher', 'Bank Receipt Voucher'),
        ('bank_payment_voucher', 'Bank Payment Voucher'),
        ('cash_receipt_voucher', 'Cash Receipt Voucher'),
        ('cash_payment_voucher', 'Cash Payment Voucher'),
        ('journal_voucher', 'Journal Voucher'),
        ('contra_voucher', 'Contra Voucher'),
    ], string='Voucher Type', default='journal_voucher')

