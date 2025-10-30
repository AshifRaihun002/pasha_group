from odoo import api, models, fields, _
from odoo.exceptions import UserError


class InheritedAccountPayRegister(models.TransientModel):
    _inherit = 'account.payment.register'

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

    available_money_requisition_ids = fields.Many2many(
        'money.requisition',
        compute='_compute_available_money_requisition_ids',
        store=False
    )
    purchase_requisition_type = fields.Selection(
        [('cash_purchase', 'Cash Purchase'), ('credit_purchase', 'Credit Purchase'),
         ('local_purchase', 'Local Purchase')], string="Purchase Type",
        default="local_purchase")

    move_type = fields.Selection(
        selection=[
            ('entry', 'Journal Entry'),
            ('out_invoice', 'Customer Invoice'),
            ('out_refund', 'Customer Credit Note'),
            ('in_invoice', 'Vendor Bill'),
            ('in_refund', 'Vendor Credit Note'),
            ('out_receipt', 'Sales Receipt'),
            ('in_receipt', 'Purchase Receipt'),
        ],
        string='Type',
        readonly=True,
        index=True,
        default="entry",
    )
    pay_voucher_type = fields.Selection([
        ('bank_receipt_voucher', 'Bank Receipt Voucher'),
        ('bank_payment_voucher', 'Bank Payment Voucher'),
        ('cash_receipt_voucher', 'Cash Receipt Voucher'),
        ('cash_payment_voucher', 'Cash Payment Voucher'),
        ('journal_voucher', 'Journal Voucher'),
        ('contra_voucher', 'Contra Voucher'),
    ], string='Voucher Type', default='journal_voucher')

    has_money_requisition = fields.Boolean(string='Has Money Requisition', default=False)
    adjust_with_IOU = fields.Boolean(string='Adjust With IOU?', default=False)
    cheque_number = fields.Char(string='Cheque Number')
    cheque_date = fields.Date(string='Cheque Date')
    is_bank_journal = fields.Boolean(string='Is Bank Journal', compute='_compute_is_bank_journal', store=False)

    # cheque_bank_name = fields.Char(string='Bank Name')

    @api.depends('journal_id')
    def _compute_is_bank_journal(self):
        for rec in self:
            rec.is_bank_journal = rec.journal_id.type == 'bank' if rec.journal_id else False

    @api.depends('journal_id')
    def _compute_available_money_requisition_ids(self):
        for rec in self:
            move = self.env['account.move'].browse(self._context.get('active_id'))
            non_filtered_mr = non_filtered_mr = self.env['money.requisition'].search([
                ('state', '=', 'disbursed'),
                ('remaining_amount', '>', 0),
                ('iou_journal_id', '=', rec.journal_id.id)
            ]).ids

            if move:
                # rec.available_money_requisition_ids = move.all_money_requisitions_ids.filtered(
                #     lambda
                #         r: r.state == 'disbursed' and r.remaining_amount > 0 and r.iou_journal_id.id == rec.journal_id.id).ids
                #
                rec.available_money_requisition_ids = non_filtered_mr
            else:
                rec.available_money_requisition_ids = False

    @api.onchange('journal_id')
    def _onchange_journal_id(self):
        move = self.env['account.move'].browse(self._context.get('active_id'))
        if move and self.journal_id:
            self.all_money_requisitions_ids = move.all_money_requisitions_ids.filtered(
                lambda r: r.iou_journal_id.id == self.journal_id.id and
                          r.state == 'disbursed' and
                          r.remaining_amount > 0
            )
        else:
            self.all_money_requisitions_ids = [(5, 0, 0)]

    @api.depends('all_money_requisitions_ids.remaining_amount')
    def _compute_remaining_money_amount(self):
        for rec in self:
            rec.remaining_money_amount = sum(rec.all_money_requisitions_ids.mapped('remaining_amount'))

    @api.onchange('adjust_with_IOU')
    def _onchange_adjust_with_IOU(self):
        """Trigger recomputation of available journals when adjust_with_IOU changes"""
        # Force recomputation of available journals by invalidating the cache
        self.invalidate_recordset(['available_journal_ids'])
        # Trigger the computation
        self._compute_available_journal_ids()

        # Reset journal_id if it's no longer available
        if self.journal_id and self.journal_id not in self.available_journal_ids:
            self.journal_id = False

    @api.model
    def _get_batch_available_journals(self, batch_result):
        journals = super(InheritedAccountPayRegister, self)._get_batch_available_journals(batch_result)

        active_id = self.env.context.get('active_id')
        move_id = self.env['account.move'].browse(active_id)
        self.purchase_requisition_type = move_id.purchase_requisition_type
        self.move_type = move_id.move_type

        # if self.purchase_requisition_type == 'local_purchase':
        #     journals = journals.filtered(lambda r: r.is_local_purchase)

        # self.adjust_with_IOU = move_id.adjust_with_IOU
        if self.adjust_with_IOU == True:
            journals = journals.filtered(lambda r: r.is_adjustable_with_iou)

        else:
            journals = journals.filtered(lambda r: not r.is_adjustable_with_iou)
        return journals

    def action_create_payments(self):
        # Store the payment values before calling super()
        payment_vals = {}
        if self.pay_voucher_type:
            payment_vals['voucher_type'] = self.pay_voucher_type
            
        # Call the original method with our additional values
        res = super(InheritedAccountPayRegister, self.with_context(
            default_voucher_type=self.pay_voucher_type
        )).action_create_payments()

        created_payment = self.env['account.payment'].search(
            [('payment_reference', '=', self.communication),
             ('journal_id', '=', self.journal_id.id)],
            order='id desc',
            limit=1
        )

        for bill in self:
            if bill.all_money_requisitions_ids:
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

                    # Optional: mark this requisition as adjusted if fully consumed
                    self.env['money.requisition.adjustment.line'].create({
                        'money_requisition_id': requisition.id,
                        'bill_id': self._context.get('active_id'),  # bill/account.move
                        'payment_id': created_payment.id,
                        'adjusted_amount': adjust_amount,
                        'date': fields.Date.today()
                    })

                    self.env['money.requisition'].write({
                        'state': 'adjusted',
                    })

                    # remaining 0: state(Pasha-MR) closed
                    if requisition.remaining_amount <= 0:
                        requisition.remaining_amount = 0  # force zero (avoid negative)
                        requisition.state = 'closed'
                        # requisition.adjustment_date = fields.Date.today()

                    remaining_to_adjust -= adjust_amount  # Deduct from remaining bill amount

        if self.cheque_number or self.cheque_date:
            payment_ids = self.env["account.payment"].search([('memo', '=', self.communication)])

            if not payment_ids:
                return res

            for payment in payment_ids:
                if self.communication:
                    payment.write({
                        "cheque_number": self.cheque_number,
                        "cheque_date": self.cheque_date,
                    })
                    # Update the related journal entry (account.move)
                    if payment.move_id:
                        payment.move_id.write({
                            "cheque_number": self.cheque_number,
                            "cheque_date": self.cheque_date,
                        })

        return res





