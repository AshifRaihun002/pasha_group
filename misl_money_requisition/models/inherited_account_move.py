from odoo import api, models, fields


class InheritedAccountMove(models.Model):
    _inherit = 'account.move'

    all_money_requisitions_ids = fields.Many2many(
        'money.requisition',
        string='Money Requisitions',
        compute='_compute_money_req_to_bill',
        store=False
    )
    purchase_requisition_type = fields.Selection(
        [('cash_purchase', 'Cash Purchase'), ('credit_purchase', 'Credit Purchase'),
         ('local_purchase', 'Local Purchase')], string="Purchase Type", tracking=True)
    # adjust_with_IOU = fields.Boolean(string='Adjust With IOU?', default=False)

    has_money_requisition = fields.Boolean(string='Has Money Requisition', default=False)
    is_journal_from_money_req = fields.Boolean(string='Is Journal From Money Requisition', default=False)
    is_journal_from_pay_wizard = fields.Boolean(string='Is Journal From Pay Wizard', default=False)

    # cheque references for cheque pay if exists:
    cheque_number = fields.Char("Cheque Number")
    cheque_date = fields.Date("Cheque Date")
    expense_type = fields.Selection([('iou', 'IOU')], compute='_compute_expense_type', store=True)

    @api.depends('expense_sheet_id')
    def _compute_expense_type(self):
        for rec in self:
            if rec.expense_sheet_id:
                rec.expense_type = 'iou'
            else:
                rec.expense_type = False

    def action_register_payment(self):
        result = super().action_register_payment()

        result['context']['default_has_money_requisition'] = True if self.all_money_requisitions_ids else False
        result['context'][
            'default_journal_id'] = self.all_money_requisitions_ids.iou_journal_id.id if self.all_money_requisitions_ids.iou_journal_id else False
        return result

    def _compute_money_req_to_bill(self):
        for rec in self:
            rec.all_money_requisitions_ids = self.env['money.requisition'].browse([])

            if rec.invoice_origin:
                po_id = self.env['purchase.order'].search([('name', '=', rec.invoice_origin)], limit=1)
                if po_id and po_id.all_money_requisitions_ids:
                    rec.all_money_requisitions_ids = po_id.all_money_requisitions_ids

    # during reversal of payments of our custom adjustments(from account.move):
    # following function inheriting will do the rest:

    def button_cancel(self):
        res = super().button_cancel()

        for move in self:
            if move.all_money_requisitions_ids:
                adjustment_lines = self.env['money.requisition.adjustment.line'].search([
                    ('bill_id', '=', move.id)
                ])

                for adjustment in adjustment_lines:
                    requisition = adjustment.money_requisition_id
                    requisition.remaining_amount += adjustment.adjusted_amount

                    # Mark original adjustment as reversed and update amount
                    adjustment.write({
                        'is_reversed': True,
                        # 'adjusted_amount': 0,  # or keep original amount
                        'reversal_date': fields.Date.today()
                    })

                    # Create reversal record
                    self.env['money.requisition.adjustment.line'].create({
                        'money_requisition_id': requisition.id,
                        'bill_id': move.id,
                        'adjusted_amount': -adjustment.adjusted_amount,
                        'date': fields.Date.today(),
                        'is_reversal': True,
                        'original_adjustment_id': adjustment.id,
                    })

                    if requisition.remaining_amount > 0:
                        requisition.state = 'approved'
                    else:
                        requisition.state = 'closed'
        return res

    #     on change journal relevant voucher type placing for entry type:
    @api.onchange('journal_id')
    def _onchange_journal_id_set_voucher_type(self):
        for move in self:
            move._set_voucher_type_from_journal()


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            journal_id = vals.get('journal_id')
            move_type = vals.get('move_type', 'entry')
            if not journal_id:
                continue

            journal = self.env['account.journal'].browse(journal_id)

            # Determine source flags
            is_from_money_req = vals.get('is_journal_from_money_req', False) or self.env.context.get(
                'default_is_journal_from_money_req', False)
            is_from_pay_wizard = vals.get('is_journal_from_pay_wizard', False) or self.env.context.get(
                'default_is_journal_from_pay_wizard', False)

            if is_from_pay_wizard:
                vals['voucher_type'] = self.env.context.get('default_voucher_type', journal.acc_voucher_type)

            elif is_from_money_req:
                vals['voucher_type'] = journal.acc_voucher_type

            else:
                if journal.type not in ('bank', 'cash') and move_type == 'entry':
                    vals['voucher_type'] = journal.acc_voucher_type
                else:
                    vals['voucher_type'] = False

        return super().create(vals_list)

    def _set_voucher_type_from_journal(self):
        """Helper method for reuse between onchange and create."""
        for move in self:
            if move.journal_id:

                if not self.is_journal_from_money_req:
                    if move.journal_id.type not in ('bank', 'cash') and move.move_type == 'entry':
                        move.voucher_type = move.journal_id.acc_voucher_type
                    else:
                        move.voucher_type = False
                else:
                    move.voucher_type = move.journal_id.acc_voucher_type
