from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    advance_ids = fields.One2many('pasha.advance.management', 'sale_order_id', string='Advance Payment')
    advance_count = fields.Integer(compute='_compute_advance_count', string='Advance Payments (Total)', store=True)
    total_advance = fields.Float(compute='_compute_total_advance', string='Total Advance', store=True)

    # SO Terms and Conditions
    so_confirmation_advance = fields.Float(
        string='Sales Order Confirmation Advance (%)',
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
            'pasha_sale_advance.sales_order_confirmation_advance', 10.0
        )),
        help='Percentage of advance payment required for sales order confirmation'
    )
    
    so_delivery_advance = fields.Float(
        string='Delivery Confirmation Advance (%)',
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
            'pasha_sale_advance.delivery_confirmation_advance', 40.0
        )),
        help='Percentage of advance payment required for delivery confirmation'
    )
    
    so_payment_failure_responsible_ids = fields.Many2many(
        'res.users',
        'so_payment_failure_responsible_rel',
        'sale_order_id',
        'user_id',
        string='Payment Failure Responsible Users',
        default=lambda self: self._get_default_payment_failure_users(),
        help='Users responsible for handling payment failures'
    )

    # Computed field for advance percentage
    advance_percentage = fields.Float(
        string='Advance Percentage (%)',
        compute='_compute_advance_percentage',
        store=True,
        help='Percentage of advance payment received (Total Advance / Amount Total * 100)'
    )

    last_payment_date = fields.Date(
        string='Last Day of Payment',
        help='Last date for payment to be made'
    )

    @api.depends('total_advance', 'amount_total')
    def _compute_advance_percentage(self):
        """Calculate the percentage of advance payment received"""
        for order in self:
            if order.amount_total > 0:
                order.advance_percentage = (order.total_advance / order.amount_total) * 100
            else:
                order.advance_percentage = 0.0

    def _get_default_payment_failure_users(self):
        """Get default payment failure responsible users from settings"""
        user_ids_param = self.env['ir.config_parameter'].sudo().get_param(
            'pasha_sale_advance.payment_failure_responsible_user_ids', ''
        )
        if user_ids_param:
            try:
                # The parameter is stored as a comma-separated string of IDs
                user_ids = [int(uid) for uid in user_ids_param.split(',') if uid]
                return [(6, 0, user_ids)]
            except (ValueError, TypeError):
                return [(6, 0, [])]
        return [(6, 0, [])]

    def _prepare_invoice(self):
        invoice_vals = super()._prepare_invoice()
        if self.advance_ids:
            invoice_vals.update({
                'sale_advance_ids': [(6, 0, self.advance_ids.ids)],
                'sale_order_id': self.id
            })
        return invoice_vals

    # @api.depends('advance_ids.advance_amount', 'advance_ids.state')
    # def _compute_total_advance(self):
    #     for order in self:
    #         order.total_advance = sum(order.advance_ids.filtered(lambda a: a.state in ['post', 'adjusted']).mapped('advance_amount')) if order.advance_ids else 0

    @api.depends('advance_ids.advance_amount', 'advance_ids.state',
                 'advance_ids.advance_adjustment_history_line_ids.adjustment_amount')
    def _compute_total_advance(self):
        for order in self:
            total = 0.0
            for adv in order.advance_ids:
                if adv.state in ['post', 'adjusted']:
                    adv_total = adv.advance_amount
                    adjustments = sum(adv.advance_adjustment_history_line_ids.mapped('adjustment_amount'))
                    adv_total += adjustments
                    adv.advance_amount = adv_total
                    total += adv_total
            order.total_advance = total

    @api.depends('advance_ids')
    def _compute_advance_count(self):
        for order in self:
            order.advance_count = len(order.advance_ids) if order.advance_ids else 0

    def button_create_advance_payment(self):
        self.ensure_one()
        return {
            'name': _('Advance Payment'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'pasha.advance.management',
            'target': 'current',
            'context': {
                'default_sale_order_id': self.id,
                'default_advance_type': 'sales',
                'default_partner_id': self.partner_invoice_id.id,
                'default_date_of_advance': fields.Date.context_today(self),
            }
        }



    def action_view_advance_payments(self):
        self.ensure_one()
        return {
            'name': _('Advance Payments'),
            'type': 'ir.actions.act_window',
            'view_mode': 'list,form',
            'res_model': 'pasha.advance.management',
            'domain': [('sale_order_id', '=', self.id)],
            'target': 'current',
        }

    def action_confirm(self):
        """Override to validate advance percentage before confirming"""
        # Validate advance percentage before confirming
        for rec in self:
            if rec.advance_percentage < rec.so_confirmation_advance:
                raise UserError(_(
                    'Cannot confirm the order!\n\n'
                    'The advance payment received (%.2f%%) is less than the required '
                    'Sales Order Confirmation Advance (%.2f%%).\n\n'
                    'Current Advance: %s / Total: %s = %.2f%%\n'
                    'Required: %.2f%%'
                ) % (
                    rec.advance_percentage,
                    rec.so_confirmation_advance,
                    rec.total_advance,
                    rec.amount_total,
                    rec.advance_percentage,
                    rec.so_confirmation_advance
                ))
        
        return super(SaleOrder, self).action_confirm()

    @api.model
    def _cron_check_payment_deadline(self):
        """
        Scheduled action to check for sale orders where:
        - last_payment_date has been reached or passed
        - order is confirmed (sale state)
        - final payment has not been cleared (either via advance or full invoice payment)
        - responsible users need to be notified
        """
        today = fields.Date.context_today(self)

        # Find sale orders with overdue payments
        # Only confirmed orders where payment deadline has passed
        overdue_orders = self.search([
            ('last_payment_date', '<=', today),
            ('last_payment_date', '!=', False),
            ('state', '=', 'sale'),  # Only confirmed orders
        ])

        # Get the email template
        template = self.env.ref('pasha_sale_advance.email_template_payment_failure', raise_if_not_found=False)

        if not template:
            return

        # Process each overdue order
        for order in overdue_orders:
            # Check if payment is not fully cleared
            # Payment can be cleared either through:
            # 1. Full advance payment (100% of order total)
            # 2. Invoices that are fully paid

            # Calculate total invoiced and paid amount
            total_invoiced_paid = 0.0
            for invoice in order.invoice_ids.filtered(lambda inv: inv.state == 'posted' and inv.move_type == 'out_invoice'):
                total_invoiced_paid += (invoice.amount_total - invoice.amount_residual)

            # Calculate total payment received (advance + invoice payments)
            total_payment_received = order.total_advance + total_invoiced_paid

            # Check if payment is insufficient (not fully paid)
            payment_percentage = (total_payment_received / order.amount_total * 100) if order.amount_total > 0 else 0

            # If payment is less than 100% (or a threshold like 95% to account for rounding)
            if payment_percentage < 95.0:
                # Check if there are responsible users to notify
                if order.so_payment_failure_responsible_ids:
                    try:
                        # Prepare email recipients
                        recipient_emails = [
                            user.email for user in order.so_payment_failure_responsible_ids
                            if user.email
                        ]
                        
                        if recipient_emails:
                            # Send email notification to all responsible users
                            for user in order.so_payment_failure_responsible_ids:
                                if user.email:
                                    template.send_mail(
                                        order.id,
                                        force_send=True,
                                        email_values={
                                            'email_to': user.email,
                                        }
                                    )

                            # Log a note on the sale order
                            order.message_post(
                                body=_(
                                    '<p><strong>Payment Overdue Notification Sent</strong></p>'
                                    '<p>Last Payment Date: %s</p>'
                                    '<p>Total Payment Received: %.2f%% (%s)</p>'
                                    '<p>Advance Received: %s</p>'
                                    '<p>Invoice Payments: %s</p>'
                                    '<p>Outstanding Amount: %s</p>'
                                    '<p>Notified users: %s</p>'
                                ) % (
                                    order.last_payment_date,
                                    payment_percentage,
                                    order.currency_id.symbol + str(round(total_payment_received, 2)),
                                    order.currency_id.symbol + str(round(order.total_advance, 2)),
                                    order.currency_id.symbol + str(round(total_invoiced_paid, 2)),
                                    order.currency_id.symbol + str(round(order.amount_total - total_payment_received, 2)),
                                    ', '.join(order.so_payment_failure_responsible_ids.mapped('name'))
                                ),
                                subject=_('Payment Deadline Overdue'),
                                message_type='notification',
                                subtype_xmlid='mail.mt_note',
                            )
                    except Exception as e:
                        # Log error but don't break the cron
                        import logging
                        _logger = logging.getLogger(__name__)
                        _logger.error('Error sending payment overdue notification for SO %s: %s', order.name, str(e))

                        # Also try to create logging record
                        try:
                            self.env['ir.logging'].sudo().create({
                                'name': 'Sale Order Payment Deadline Check',
                                'type': 'server',
                                'level': 'error',
                                'message': 'Error sending payment overdue notification for SO %s: %s' % (order.name, str(e)),
                                'path': 'pasha_sale_advance.sale_order',
                                'func': '_cron_check_payment_deadline',
                                'line': '1',
                            })
                        except:
                            pass  # If logging fails, just continue
