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
