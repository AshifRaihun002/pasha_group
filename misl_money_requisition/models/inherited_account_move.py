from odoo import api, models, fields, _
from odoo.exceptions import UserError


class InheritedAccountMove(models.Model):
    _inherit = 'account.move'
    _description = 'Inherited Account Move for Money Requisition appearance on Billing Form View'

    all_money_requisition_id = fields.Many2one(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_money_req_to_bill',
        store=False
    )
    x_iou_adjusted = fields.Boolean(string='IOU Adjusted', default=False)
    x_iou_adjusted_amount = fields.Float(string='Adjusted Amount')

    def _compute_money_req_to_bill(self):
        for rec in self:
            rec.all_money_requisition_id = self.env['money.requisition'].browse([])

            if rec.invoice_origin:
                po_id = self.env['purchase.order'].search([('name', '=', rec.invoice_origin)], limit=1)
                if po_id and po_id.all_money_requisition_id:
                    rec.all_money_requisition_id = po_id.all_money_requisition_id


    # adjustment of bill for disbursed amount
    def action_adjust_bil(self):
        for bill in self:
            if bill.state != 'posted':
                raise UserError(_('Only posted bills can be adjusted.'))

            if bill.payment_state in ('paid',):
                raise UserError(_('This bill is already fully paid.'))

            if not bill.all_money_requisition_id:
                raise UserError(_('Please link this bill to a Money Requisition before adjusting.'))

            requisition = bill.all_money_requisition_id

            if requisition.state != 'disbursed':
                raise UserError(_('Only disbursed money requisitions can be adjusted.'))

            total_to_adjust = requisition.iou_total_money_amount
            total_adjusted = requisition.total_expense
            remaining_to_adjust = total_to_adjust - total_adjusted

            if remaining_to_adjust <= 0:
                raise UserError(_('No remaining amount left to adjust from this IOU.'))

            bill_amount = bill.amount_residual
            adjust_amount = min(bill_amount, remaining_to_adjust)

            if adjust_amount <= 0:
                raise UserError(_('Adjustment amount cannot be zero.'))

            # Track adjustment fields on bill
            bill.write({
                'x_iou_adjusted_amount': adjust_amount,
                'x_iou_adjusted': True,
            })

            # Adjustment Journal Entry — uses requisition's iou_journal_id
            adjustment_move_vals = {
                'ref': f"{requisition.name} - Adjustment for Bill {bill.name}",
                'date': fields.Date.today(),
                # Use IOU Journal(pasha)
                'journal_id': requisition.iou_journal_id.id,
                'line_ids': [
                    # Credit IOU Account (reduce IOU balance)
                    (0, 0, {
                        'account_id': requisition.iou_account_id.id,
                        'name': f'Adjustment for {bill.name}',
                        'credit': adjust_amount,
                        'debit': 0.0,
                    }),
                    # Debit Payment Journal's account (reverse expense payment)
                    (0, 0, {
                        'account_id': requisition.payment_journal_id.default_account_id.id,
                        'name': f'Adjustment for {bill.name}',
                        'debit': adjust_amount,
                        'credit': 0.0,
                    }),
                ]
            }

            adjustment_move = self.env['account.move'].create(adjustment_move_vals)
            adjustment_move.action_post()

            # Link adjustment move to money requisition (optional: store last adj move)
            requisition.adjustment_move_id = adjustment_move.id

            # Update total expense & remaining balance
            requisition.total_expense += adjust_amount
            requisition.remaining_amount = total_to_adjust - requisition.total_expense

            # If fully adjusted, mark as adjusted
            if requisition.remaining_amount <= 0:
                requisition.state = 'adjusted'
                requisition.adjustment_date = fields.Date.today()
