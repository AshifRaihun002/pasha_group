from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class ReturnPaymentJournal(models.TransientModel):
    _name = 'payment.return.journal.wizard'
    _description = 'Payment Return Journal Wizard'

    payment_return_journal = fields.Many2one('account.journal', string='Payment Return Journal',
                                             domain="[('type', 'in', ('bank', 'cash'))]", required=True)
    money_requisition_id = fields.Many2one('money.requisition', string="Money Requisition",
                                           default=lambda self: self.env.context.get('money_requisition_id', False))
    money_requisition_state = fields.Selection(
        related='money_requisition_id.state',
        string="Requisition State",
    )
    returned_date = fields.Date(string='Returned Date')

    def action_return_remaining(self):
        if not self.returned_date:
            raise ValidationError(_("Please Input the Return Date First!"))

        # Create Reverse Journal Entry
        for requisition in self.money_requisition_id:
            if requisition.remaining_amount <= 0:
                raise UserError(_("No remaining amount to return."))

            if requisition.state == 'closed':
                raise UserError(_("This requisition is already closed."))

            return_amount = requisition.remaining_amount
            move_vals = {
                'ref': f"Return of remaining IOU for {requisition.name}",
                'date': fields.Date.today(),
                'journal_id': requisition.iou_journal_id.id,
                'move_type': 'entry',
                'line_ids': [
                    (0, 0, {
                        'account_id': requisition.payment_journal_id.default_account_id.id,
                        'name': f'Return of remaining amount for {requisition.name}',
                        'credit': return_amount,
                        'debit': 0.0,
                    }),
                    (0, 0, {
                        'account_id': requisition.iou_journal_id.default_account_id.id,
                        'name': f'Return of remaining amount for {requisition.name}',
                        'debit': return_amount,
                        'credit': 0.0,
                    }),
                ]
            }

            # Log to history
            self.env['money.requisition.remaining.history.line'].create({
                'money_requisition_id': requisition.id,
                'returned_date': self.returned_date,
                'remaining_amount': return_amount,
                'payment_return_journal': requisition.iou_journal_id.id,
            })


            return_move = self.env['account.move'].create(move_vals)
            return_move.action_post()
            requisition.remaining_amount = 0.0
            requisition.state = 'closed'
            requisition.returned_date = fields.Date.today()
            # requisition.return_move_id = return_move.id
