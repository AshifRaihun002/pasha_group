from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ApprovalConfig(models.Model):
    _inherit = 'approval.config'

    approval_type = fields.Selection(selection_add=[('journal_entry', 'Journal Entry')],
                                     ondelete={'journal_entry': 'set default'})


class AccountMoveApprovalHistory(models.Model):
    _name = 'account.move.approval.history'
    _description = 'Approval History'

    name = fields.Char(string="Name")
    date = fields.Datetime(string="Date")
    from_stage_id = fields.Many2one('approval.line', string="From Stage",
                                    domain="[('config_id.approval_type', '=', 'journal_entry')]", readonly=True)
    to_stage_id = fields.Many2one('approval.line', string="To Stage",
                                  domain="[('config_id.approval_type', '=', 'journal_entry')]", readonly=True)
    user_id = fields.Many2one('res.users', string="User")
    move_id = fields.Many2one('account.move', string="Journal")
    notes = fields.Text(string="Notes", readonly=True)


class AccountMove(models.Model):
    _inherit = 'account.move'

    # Override state field to add 'confirm' state for journal entries
    state = fields.Selection(
        selection_add=[('confirm', 'Confirmed')],
        ondelete={'confirm': 'set default'}
    )

    # Audited field - similar to checked but with specific group access
    audited = fields.Boolean(
        string='Audited',
        tracking=True,
        help="Check this box to mark this journal entry as audited. Only members of the 'Journal Entry Auditor' group can modify this field.",
        copy=False,
        readonly=False
    )

    # Computed field to check if current user can edit audited field
    can_edit_audited = fields.Boolean(
        string='Can Edit Audited',
        compute='_compute_can_edit_audited',
        help="Determines if the current user can edit the audited field"
    )

    # Collected Amount for customer invoices (Total - Residual)
    collected_amount = fields.Monetary(
        string="Collected Amount",
        compute='_compute_collected_amount',
        store=True,
        currency_field='currency_id'
    )
    
    # Paid Amount for vendor bills (Total - Residual)
    paid_amount = fields.Monetary(
        string="Paid Amount",
        compute='_compute_paid_amount',
        store=True,
        currency_field='currency_id'
    )

    # Approval fields for journal entries
    approval_stage_id = fields.Many2one(
        'approval.line',
        string="Approval Stage",
        domain="[('config_id.approval_type', '=', 'journal_entry'), ('company_id', '=', company_id)]",
        readonly=True,
        help="Current approval stage.",
        tracking=True,
        copy=False
    )

    is_approved = fields.Boolean(
        default=False,
        string="Is Approved",
        readonly=True,
        copy=False,
        tracking=True
    )

    approval_history_line_ids = fields.One2many(
        'account.move.approval.history',
        'move_id',
        string="Approval History"
    )

    voucher_type = fields.Selection([
        ('cash_payment_voucher', 'Cash Payment Voucher'),
        ('cash_receipt_voucher', 'Cash Receipt Voucher'),
        ('bank_payment_voucher', 'Bank Payment Voucher'),
        ('bank_receipt_voucher', 'Bank Receipt Voucher'),
        ('journal_voucher', 'Journal Voucher'),
        ('contra_voucher', 'Contra Voucher')
    ], string="Voucher Type")

    purchase_journal_entry_id = fields.Many2one('account.move', string='Purchase Journal Entry')
    sale_journal_entry_id = fields.Many2one('account.move', string='Sale Journal Entry')
    finished_good_picking_id = fields.Many2one('stock.picking', string='Finished Good Picking')

    @api.depends_context('uid')
    def _compute_can_edit_audited(self):
        """Check if current user is in the auditor group"""
        is_auditor = self.env.user.has_group('pasha_accounting.group_account_auditor')
        for move in self:
            move.can_edit_audited = is_auditor

    def write(self, vals):
        """Override write to restrict audited field modification to auditor group only"""
        if 'audited' in vals and not self.env.user.has_group('pasha_accounting.group_account_auditor'):
            raise UserError(_("Only members of the 'Journal Entry Auditor' group can modify the Audited field."))
        return super(AccountMove, self).write(vals)

    @api.depends('amount_total', 'amount_residual', 'move_type')
    def _compute_collected_amount(self):
        """Calculate collected amount for customer invoices"""
        for move in self:
            if move.move_type in ['out_invoice', 'out_refund']:
                move.collected_amount = move.amount_total - move.amount_residual
            else:
                move.collected_amount = 0.0

    @api.depends('amount_total', 'amount_residual', 'move_type')
    def _compute_paid_amount(self):
        """Calculate paid amount for vendor bills"""
        for move in self:
            if move.move_type in ['in_invoice', 'in_refund']:
                move.paid_amount = move.amount_total - move.amount_residual
            else:
                move.paid_amount = 0.0

    def _log_approval_history(self, from_stage, to_stage, notes=''):
        """Log approval history when stage changes"""
        self.env['account.move.approval.history'].sudo().create({
            'name': f"Approval moved from {from_stage.name} to {to_stage.name}",
            'date': fields.Datetime.now(),
            'from_stage_id': from_stage.id,
            'to_stage_id': to_stage.id,
            'user_id': self.env.user.id,
            'move_id': self.id,
            'notes': notes
        })

    def action_confirm(self):
        """Confirm journal entry and set initial approval stage"""
        for move in self:
            if move.move_type != 'entry':
                raise UserError(_("Only journal entries can be confirmed for approval."))

            if move.state != 'draft':
                raise UserError(_("Only draft journal entries can be confirmed."))

            # Ensure the journal entry has lines before confirming
            if not move.line_ids:
                raise UserError(_("Please add journal items before confirming the journal entry."))

            # Get the first approval stage
            first_stage = self.env['approval.line'].search([
                ('config_id.approval_type', '=', 'journal_entry'),
                ('company_id', '=', move.company_id.id)
            ], order='sequence asc', limit=1)

            if not first_stage:
                raise UserError(_("No approval workflow configured for journal entries. Please configure approval stages first."))

            move.write({
                'state': 'confirm',
                'approval_stage_id': first_stage.id,
                'is_approved': False
            })

            # Log initial confirmation
            self.env['account.move.approval.history'].sudo().create({
                'name': f"Journal Entry Confirmed",
                'date': fields.Datetime.now(),
                'from_stage_id': False,
                'to_stage_id': first_stage.id,
                'user_id': self.env.user.id,
                'move_id': move.id,
                'notes': 'Journal entry confirmed and sent for approval'
            })

    def action_approve_stage(self):
        """Approve current stage and move to next stage or post if final stage"""
        self.ensure_one()

        if self.state not in ('confirm', 'draft'):
            raise UserError(_("Only confirmed journal entries can be approved."))

        current_stage = self.approval_stage_id

        if not current_stage:
            raise UserError(_("No approval stage found. Please confirm the journal entry first."))

        # Check if current user is allowed to approve this stage
        if self.env.user not in current_stage.user_ids:
            raise UserError(_("You are not allowed to approve this stage."))

        # Search for next stage
        next_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'journal_entry'),
            ('company_id', '=', self.company_id.id),
            ('sequence', '>', current_stage.sequence)
        ], order='sequence', limit=1)

        if next_stage:
            # Move to next stage
            self._log_approval_history(current_stage, next_stage)
            self.approval_stage_id = next_stage.id
        else:
            # Final stage - mark as approved and post
            self.write({
                'is_approved': True,
            })

            # Log completion
            self.env['account.move.approval.history'].sudo().create({
                'name': f"Approval Completed at {current_stage.name}",
                'date': fields.Datetime.now(),
                'from_stage_id': current_stage.id,
                'to_stage_id': False,
                'user_id': self.env.user.id,
                'move_id': self.id,
                'notes': 'All approval stages completed. Posting journal entry.'
            })

            # Post the journal entry
            self.action_post()

    def action_sent_back(self, notes=''):
        """Send back to previous approval stage"""
        self.ensure_one()

        if self.state != 'confirm':
            raise UserError(_("Only confirmed journal entries can be sent back."))

        current_stage = self.approval_stage_id

        if not current_stage:
            raise UserError(_("No approval stage found."))

        # Check if current user is allowed to send back from this stage
        if self.env.user not in current_stage.user_ids:
            raise UserError(_("You are not allowed to send back from this stage."))

        # Search for previous stage
        previous_stage = self.env['approval.line'].search([
            ('config_id.approval_type', '=', 'journal_entry'),
            ('company_id', '=', self.company_id.id),
            ('sequence', '<', current_stage.sequence)
        ], order='sequence DESC', limit=1)

        if not previous_stage:
            # If no previous stage, send back to draft
            self.write({
                'state': 'draft',
                'approval_stage_id': False,
                'is_approved': False
            })

            self.env['account.move.approval.history'].sudo().create({
                'name': f"Sent back to Draft from {current_stage.name}",
                'date': fields.Datetime.now(),
                'from_stage_id': current_stage.id,
                'to_stage_id': False,
                'user_id': self.env.user.id,
                'move_id': self.id,
                'notes': notes or 'Sent back to draft for corrections'
            })
        else:
            # Move to previous stage
            self._log_approval_history(current_stage, previous_stage, notes=notes)
            self.write({
                'approval_stage_id': previous_stage.id,
                'is_approved': False
            })

    def button_sent_back(self):
        """Open wizard for sending back with notes"""
        return {
            'name': "Approval Send Back",
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'approval.sent.back.wizard.account.move',
            'view_id': self.env.ref('pasha_accounting.sent_back_wizard_form').id,
            'target': 'new',
        }

    def action_post(self):
        res = super(AccountMove, self).action_post()
        for move in self:
            if move.move_type == 'in_invoice':
                if not move.purchase_journal_entry_id:
                    po_related_line = move.invoice_line_ids.filtered(
                        lambda l: (
                                (l.purchase_line_id or l.purchase_order_id)
                                and l.product_id
                                and l.product_id.type == "consu"
                                and l.product_id.categ_id.property_valuation == "real_time"
                                and l.product_id.categ_id.property_cost_method == "average"
                        )
                    )
                    if po_related_line:
                        partner = move.partner_id

                        move_lines_vals = []
                        total_amount = 0.0

                        for line in po_related_line:
                            accounts_data = line.product_id.product_tmpl_id.get_product_accounts()
                            stock_input_acc = accounts_data.get('stock_input')
                            if not stock_input_acc:
                                raise UserError(
                                    _("No stock incoming account defined on product %s") % line.product_id.display_name)

                            line_amount = line.price_subtotal or line.debit or line.credit
                            total_amount += line_amount

                            move_lines_vals.append((0, 0, {
                                'name': _('Stock Incoming for %s') % line.product_id.display_name,
                                'account_id': stock_input_acc.id,
                                'credit': line_amount,
                                'debit': 0.0,
                                'partner_id': partner.id,
                                'product_id': line.product_id.id,
                            }))

                            move_lines_vals.append((0, 0, {
                                'name': _('Product Category Input Account'),
                                'account_id': line.product_id.categ_id.input_categ_account_id.id,
                                'debit': line_amount,
                                'credit': 0.0,
                                'partner_id': partner.id,
                            }))

                        journal = move.journal_id
                        if not journal:
                            raise UserError(_("No journal found for the Bill %s") % move.name)

                        extra_move = self.env['account.move'].sudo().create({
                            'journal_id': journal.id,
                            'date': move.date,
                            'ref': _('Extra Journal Entry for %s') % move.name,
                            'line_ids': move_lines_vals,
                            'company_id': move.company_id.id
                        })

                        move.purchase_journal_entry_id = extra_move.id
                        extra_move.sudo().action_post()

                if move.purchase_journal_entry_id and move.purchase_journal_entry_id.state == 'draft':
                    move.purchase_journal_entry_id.sudo().action_post()

            elif move.move_type == 'out_invoice':
                if not move.sale_journal_entry_id:
                    so_related_line = move.invoice_line_ids.filtered(
                        lambda l: (
                                l.sale_line_ids
                                and l.product_id
                                and l.product_id.type == "consu"
                                and l.product_id.categ_id.property_valuation == "manual_periodic"
                                and l.product_id.categ_id.property_cost_method == "standard"
                        )
                    )
                    if so_related_line:
                        partner = move.partner_id
                        move_lines_vals = []

                        for line in so_related_line:
                            line_amount = line.price_subtotal or line.debit or line.credit

                            move_lines_vals.append((0, 0, {
                                'name': _('Billing in Progress for %s') % line.product_id.display_name,
                                'account_id': line.product_id.categ_id.billing_in_process_account_id.id,
                                'credit': line_amount,
                                'debit': 0.0,
                                'partner_id': partner.id,
                                'product_id': line.product_id.id,
                            }))

                            move_lines_vals.append((0, 0, {
                                'name': _('Product Category Outgoing Account'),
                                'account_id': line.product_id.categ_id.delivery_interim_account_id.id,
                                'debit': line_amount,
                                'credit': 0.0,
                                'partner_id': partner.id,
                                'product_id': line.product_id.id,
                            }))

                        journal = move.journal_id
                        if not journal:
                            raise UserError(_("No journal found for the Bill %s") % move.name)

                        so_extra_move = self.env['account.move'].sudo().create({
                            'journal_id': journal.id,
                            'date': move.date,
                            'ref': _('Extra Journal Entry for %s') % move.name,
                            'line_ids': move_lines_vals,
                            'company_id': move.company_id.id
                        })

                        move.sale_journal_entry_id = so_extra_move.id
                        so_extra_move.sudo().action_post()

                if move.sale_journal_entry_id and move.sale_journal_entry_id.state == 'draft':
                    move.sale_journal_entry_id.sudo().action_post()

        return res

    def button_draft(self):
        res = super().button_draft()
        for move in self:
            # Reset approval fields when moving back to draft
            if move.move_type == 'entry':
                move.write({
                    'approval_stage_id': False,
                    'is_approved': False,
                })

            # Reset purchase/sale journal entries
            if move.purchase_journal_entry_id:
                move.purchase_journal_entry_id.sudo().button_draft()
                move.purchase_journal_entry_id.sudo().unlink()
                move.purchase_journal_entry_id = False
            if move.sale_journal_entry_id:
                move.sale_journal_entry_id.sudo().button_draft()
                move.sale_journal_entry_id.sudo().unlink()
                move.sale_journal_entry_id = False

        return res

