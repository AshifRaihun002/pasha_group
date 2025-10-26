from odoo import fields, models, api, _


class ResCompany(models.Model):
    _inherit = "res.company"

    advance_account_id = fields.Many2one('account.account', string="Advance Account")


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    advance_account_id = fields.Many2one(
        comodel_name='account.account',
        related="company_id.advance_account_id",
        string="Advance Account", readonly=False,
        domain="[('account_type', '=', 'liability_payable')]",
        help="Payable account for Advance"
    )

    # Sales Terms and Conditions
    sales_order_confirmation_advance = fields.Float(
        string='Sales Order Confirmation Advance (%)',
        default=10.0,
        digits=(16, 2),
        config_parameter='pasha_sale_advance.sales_order_confirmation_advance',
        help='Default percentage of advance payment required for sales order confirmation'
    )
    
    delivery_confirmation_advance = fields.Float(
        string='Delivery Confirmation Advance (%)',
        default=40.0,
        digits=(16, 2),
        config_parameter='pasha_sale_advance.delivery_confirmation_advance',
        help='Default percentage of advance payment required for delivery confirmation'
    )
    
    payment_failure_responsible_user_ids = fields.Many2many(
        'res.users',
        'payment_failure_responsible_users_rel',
        'config_id',
        'user_id',
        string='Payment Failure Responsible Users',
        help='Users responsible for handling payment failures'
    )

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()
        params = self.env['ir.config_parameter'].sudo()
        user_ids_str = params.get_param('pasha_sale_advance.payment_failure_responsible_user_ids', '')
        
        if user_ids_str:
            try:
                user_ids = [int(uid) for uid in user_ids_str.split(',') if uid.strip()]
                res['payment_failure_responsible_user_ids'] = [(6, 0, user_ids)]
            except (ValueError, TypeError):
                res['payment_failure_responsible_user_ids'] = [(6, 0, [])]
        else:
            res['payment_failure_responsible_user_ids'] = [(6, 0, [])]
        
        return res

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        params = self.env['ir.config_parameter'].sudo()
        
        # Convert Many2many field to comma-separated string
        user_ids = self.payment_failure_responsible_user_ids.ids
        user_ids_str = ','.join(map(str, user_ids)) if user_ids else ''
        params.set_param('pasha_sale_advance.payment_failure_responsible_user_ids', user_ids_str)