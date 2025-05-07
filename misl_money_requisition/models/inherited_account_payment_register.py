from email.policy import default

from odoo import api, models, fields, _
from odoo.exceptions import UserError


class InheritedAccountPayRegister(models.TransientModel):
    _inherit = 'account.payment.register'

    # all_money_requisitions_ids = fields.Many2many(
    #     'money.requisition',
    #     string='Money Requisitions',
    #     compute='_compute_money_req_to_pay',
    #     store=False
    # )
    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
    )
    remaining_money_amount = fields.Integer(string='Total Remaining Money Amount',
                                            compute='_compute_remaining_money_amount',
                                            store=True)

    iou_journal_id = fields.Many2one(
        related="all_money_requisitions_ids.iou_journal_id",
        string='IOU Journal',
        domain="[('type', 'in', ('general', 'purchase'))]",
        required=True,
    )

    @api.depends('all_money_requisitions_ids.remaining_amount')
    def _compute_remaining_money_amount(self):
        for rec in self:
            rec.remaining_money_amount = sum(rec.all_money_requisitions_ids.mapped('remaining_amount'))

    @api.model
    def _get_batch_available_journals(self, batch_result):
        journals = super(InheritedAccountPayRegister, self)._get_batch_available_journals(batch_result)

        active_id = self.env.context.get('active_id')
        move_id = self.env['account.move'].browse(active_id)
        purchase_requisition_type = move_id.purchase_requisition_type
        if purchase_requisition_type == 'cash_purchase':
            journals = journals.filtered(lambda r: r.is_cash_purchase)
        return journals

    def action_adjust_bill(self):
        for bill in self:
            total_money_amount = sum(bill.all_money_requisitions_ids.mapped('remaining_amount'))
            total_adjusted = bill.amount
            remaining_to_adjust = total_money_amount - total_adjusted

            if remaining_to_adjust <= 0:
                raise UserError(_('No remaining amount left to adjust from this IOU.'))

            bill_amount = bill.amount_residual
            adjust_amount = min(bill_amount, remaining_to_adjust)

            if adjust_amount <= 0:
                raise UserError(_('Adjustment amount cannot be zero.'))


            requisition = bill.all_money_requisitions_ids.filtered(lambda r: r.state == 'disbursed')
            requisition = requisition[0]  # Pick first disbursed requisition

            requisition.total_expense += adjust_amount
            requisition.remaining_amount = total_money_amount - requisition.total_expense

            if requisition.remaining_amount <= 0:
                requisition.state = 'adjusted'
                requisition.adjustment_date = fields.Date.today()

    def action_create_payments(self):
        res = super(InheritedAccountPayRegister, self).action_create_payments()
        for bill in self:
            if sum(bill.all_money_requisitions_ids.mapped('remaining_amount')) < bill.amount:
                raise UserError(_("Bill Amount Can't  be greater than the Remaining Amount of Money Requisitions"))

            total_bill_amount = bill.amount

            remaining_to_adjust = total_bill_amount

            for requisition in bill.all_money_requisitions_ids.sorted(lambda r: r.id):
                if remaining_to_adjust <= 0:
                    break

                requisition_remaining = requisition.remaining_amount

                if requisition_remaining <= 0:
                    continue

                # Decide how much to adjust from this requisition
                adjust_amount = min(requisition_remaining, remaining_to_adjust)

                # Update requisition fields for adjustment
                requisition.total_expense += adjust_amount
                requisition.remaining_amount -= adjust_amount

                # Optional: mark this requisition as adjusted if fully consumed
                if requisition.remaining_amount <= 0:
                    requisition.state = 'adjusted'
                    requisition.adjustment_date = fields.Date.today()

                self.env['money.requisition.adjustment.line'].create({
                    'money_requisition_line_id': requisition.id,
                    'bill_id': self._context.get('active_id'),  # bill/account.move
                    'adjusted_amount': adjust_amount,
                })

                remaining_to_adjust -= adjust_amount  # Deduct from remaining bill amount

            # After loop, remaining_to_adjust should be zero
            if remaining_to_adjust > 0:
                raise UserError(_("Adjustment failed: could not fully allocate the bill amount."))

        return res
