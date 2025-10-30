# -*- coding: utf-8 -*-
from odoo import models
from odoo.exceptions import UserError


class MailComposeMessageOffer(models.TransientModel):
    _inherit = 'mail.compose.message'

    def action_send_mail(self):
        """Override to update sales stage only when email is actually sent"""
        # Call parent first to send the email
        res = super(MailComposeMessageOffer, self).action_send_mail()

        # Only update stage if this is the offer wizard and email was sent successfully
        is_offer = self._context.get('is_offer_wizard', False)
        active_model = self._context.get('active_model', '')

        if is_offer and active_model == 'sale.order':
            sale_orders = self.env['sale.order'].browse(self._context.get('active_ids', []))
            
            for sale_order in sale_orders:
                current_stage = sale_order.sales_stage_id
                next_stage = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)
                
                if next_stage and self.env.user in current_stage.user_ids:
                    sale_order.sales_stage_id = next_stage.id
                elif next_stage and self.env.user not in current_stage.user_ids:
                    raise UserError("You are not allowed to approve this stage!")
        
        return res

