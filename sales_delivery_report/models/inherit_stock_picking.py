from odoo import _, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def action_send_delivery_summary_email(self):
        self.ensure_one()

        if self.picking_type_code != 'outgoing':
            raise UserError(_('This action is only for outgoing deliveries.'))

        template = self.env.ref('sales_delivery_report.sale_delivery_summary_email_template', raise_if_not_found=False)
        if not template:
            raise UserError(_('Email template not found.'))
        compose_form = self.env.ref('mail.email_compose_message_wizard_form', raise_if_not_found=False)

        if not self.partner_id.email:
            raise UserError("No email address found for the customer.")

        ctx = {
            'default_model': 'stock.picking',
            'default_res_ids': self.ids,
            'default_use_template': True,
            'default_template_id': template.id,
            'default_composition_mode': 'comment',
            'default_email_to': self.partner_id.email,
            'mark_rfq_as_sent': False,
            'custom_layout': 'mail.mail_notification_light',
            'force_email': True,
        }
        return {
            'name': _('Compose Delivery Email'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(compose_form.id, 'form')],
            'view_id': compose_form.id,
            'target': 'new',
            'context': ctx,
        }

    # OPTIONAL: Auto-send after delivery is completed
    # def _action_done(self):
    #     res = super()._action_done()
    #
    #     to_send = self.filtered(lambda p: p.picking_type_code == 'outgoing' and p.partner_id and p.partner_id.email)
    #     template = self.env.ref('sales_delivery_report.sale_delivery_summary_email_template', raise_if_not_found=False)
    #     if template and to_send:
    #
    #         for picking in to_send:
    #             try:
    #                 template.send_mail(picking.id, force_send=True)
    #             except Exception:
    #                 self.env.cr.rollback()
    #             picking.message_post(body=_('Failed to auto-send delivery email. Please use the "Send Delivery Email" button.'))
    #     return res
