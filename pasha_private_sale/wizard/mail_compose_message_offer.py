# -*- coding: utf-8 -*-
from odoo import models, fields as odoo_fields
from odoo.exceptions import UserError


class MailComposeMessageOffer(models.TransientModel):
    _inherit = 'mail.compose.message'

    def action_send_mail(self):
        """Override to update sales stage only when email is actually sent"""
        # Only update stage if this is the offer wizard and email was sent successfully
        is_offer = self._context.get('is_offer_wizard', False)
        active_model = self._context.get('active_model', '')

        # Call parent to send the email
        res = super(MailComposeMessageOffer, self).action_send_mail()

        # Only update stage and log after successful send
        if is_offer and active_model == 'sale.order':
            sale_orders = self.env['sale.order'].browse(self._context.get('active_ids', []))
            
            for sale_order in sale_orders:
                # Post message in chatter to log the offer was sent
                sale_order.message_post(
                    body=f"Offer Quotation for {sale_order.partner_id.name} sent via email on {odoo_fields.Date.today()}.",
                )

                current_stage = sale_order.sales_stage_id
                next_stage = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)
                
                if next_stage:
                    if self.env.user in current_stage.user_ids:
                        sale_order.sales_stage_id = next_stage.id
                    else:
                        raise UserError("You are not allowed to approve this stage!")

        return res

    def action_skip_and_update_stage(self):
        """Skip email sending but update the sales stage (for manual offer sending)"""
        is_offer = self._context.get('is_offer_wizard', False)
        active_model = self._context.get('active_model', '')

        if is_offer and active_model == 'sale.order':
            sale_orders = self.env['sale.order'].browse(self._context.get('active_ids', []))

            for sale_order in sale_orders:
                current_stage = sale_order.sales_stage_id
                next_stage = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)

                if next_stage:
                    if self.env.user in current_stage.user_ids:
                        # Update stage without sending email
                        sale_order.sales_stage_id = next_stage.id

                        # Log in chatter that stage was updated without sending email
                        sale_order.message_post(
                            body=f"Sales stage updated to '{next_stage.name}' on {odoo_fields.Date.today()}. "
                                 f"Offer email was not sent - to be sent manually.",
                        )
                    else:
                        raise UserError("You are not allowed to approve this stage!")

        return {'type': 'ir.actions.act_window_close'}

