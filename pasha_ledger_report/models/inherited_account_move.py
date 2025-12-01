from odoo import models,fields


class AccountMove(models.Model):
    _inherit = 'account.move'

    approval_config_id = fields.Many2one(
        'approval.config',
        string='Approval Configuration'
    )
    custom_narration = fields.Char(
        string='Custom Narration'
    )

    def action_custom_print(self):
        return self.env.ref('pasha_ledger_report.report_custom_invoice').report_action(self)

    def get_custom_report_title(self):
        # Fallback
        if self.voucher_type:
            return ' '.join(word.capitalize() for word in self.voucher_type.split('_'))

        # Priority 2: journal name
        if self.journal_id:
            return self.journal_id.name
        return "Invoice"

    def get_amount_in_words(self):
        total = sum(line.debit for line in self.line_ids) or sum(line.credit for line in self.line_ids)
        if total:
            return self.currency_id.amount_to_text(total)
        return "Zero Taka Only"

