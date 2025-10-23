from odoo import fields, models, api, _
import base64
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    project_id = fields.Many2one('project.project', string='Project', copy=True)
    contact_number = fields.Char(related='partner_id.phone', string='Contact Number', readonly=True)
    is_private_sale = fields.Boolean(string='Is Private Sale')
    is_tender_sale = fields.Boolean()
    tender_to_confirm = fields.Boolean(string='Tender to Confirm', default=False, help="If checked, this sale order is a tender that needs confirmation.")
    sales_stage_id = fields.Many2one(
        'sales.stage',
        string='Sales Stage',
        domain="[('is_costing', '=', True), ('is_done_stage', '=', True)] if is_tender_sale else []",
        default=lambda self: self.env['sales.stage'].search([], order='sequence', limit=1), copy=False
    )
    #
    # sales_stage_id = fields.Many2one(
    #     'sales.stage',
    #     string='Sales Stage',
    #     domain="[('skip_for_tender', '=', False) if is_tender_sale else ()]",
    #     default=lambda self: self._get_default_sales_stage()
    # )


    is_offering = fields.Boolean(related='sales_stage_id.is_offering')
    is_negotiation = fields.Boolean(related='sales_stage_id.is_negotiation')
    is_costing = fields.Boolean(related='sales_stage_id.is_costing')
    order_collected_by = fields.Char(string='Order Collected By')
    is_to_be_approved = fields.Boolean(string='Is To Be Approved')
    is_approval_toggle = fields.Boolean(string='Is Approved', default=True, copy=False)
    is_initial_stage = fields.Boolean(string='Initial Stage', default=True, copy=False)

    quotation_selection_id = fields.One2many('quotation.selection.description', 'sale_order_id')
    quotation_title = fields.Char(string='Quotation Title', required=True, default='Quotation')
    is_revised = fields.Boolean(string='Is Revised', default=False, copy=False)
    parent_so_id = fields.Many2one('sale.order', string='Parent Sales Order', ondelete='cascade')
    warranty_days = fields.Integer(string='Warranty (Days)')

    # SO Terms and Conditions
    so_confirmation_advance = fields.Float(
        string='Sales Order Confirmation Advance (%)',
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
            'pasha_private_sale.sales_order_confirmation_advance', 10.0
        )),
        help='Percentage of advance payment required for sales order confirmation'
    )
    
    so_delivery_advance = fields.Float(
        string='Delivery Confirmation Advance (%)',
        default=lambda self: float(self.env['ir.config_parameter'].sudo().get_param(
            'pasha_private_sale.delivery_confirmation_advance', 40.0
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

    # @api.model_create_multi
    # def create(self, vals_list):
    #     for rec in vals_list:
    #         if not rec.get("order_line"):
    #             raise UserError(_("No Order Line is added. Hence, You cannot create an empty Sale Order!"))
    #     return super(SaleOrder, self).create(vals_list)

    def _get_default_payment_failure_users(self):
        """Get default payment failure responsible users from settings"""
        user_ids_param = self.env['ir.config_parameter'].sudo().get_param(
            'pasha_private_sale.payment_failure_responsible_user_ids', ''
        )
        if user_ids_param:
            try:
                # The parameter is stored as a comma-separated string of IDs
                user_ids = [int(uid) for uid in user_ids_param.split(',') if uid]
                return [(6, 0, user_ids)]
            except (ValueError, TypeError):
                return [(6, 0, [])]
        return [(6, 0, [])]

    @api.constrains('order_line')
    def _check_order_line_existence(self):
        for order in self:
            if not order.order_line:
                raise UserError(_("No Order Line is added. Hence, You cannot create an empty Sale Order!"))
        return True


    def action_draft(self):
        """Override action_draft to reset sales stage and approval fields"""
        res = super(SaleOrder, self).action_draft()
        for rec in self:
            # Reset to initial sales stage (first stage in sequence)
            initial_stage = self.env['sales.stage'].search([], order='sequence', limit=1)
            rec.write({
                'sales_stage_id': initial_stage.id if initial_stage else False,
                'is_to_be_approved': False,
                'is_approval_toggle': True,
                'is_initial_stage': True,
                'is_offering': False,
                'is_negotiation': False,
                'is_costing': False,

            })
        return res

    def action_log_negotiation(self):
        report = self.env.ref('sale.action_report_saleorder')
        pdf_content, _ = report._render_qweb_pdf(report.id, [self.id])

        filename = f"{self.name}_Quotation.pdf"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(pdf_content),
            'res_model': 'sale.order',
            'res_id': self.id,
            'mimetype': 'application/pdf',
        })

        # Post in chatter
        self.message_post(
            body=f"Negotiate Quotation for {self.partner_id.name} generated on {fields.Date.today()} and attached.",
            attachment_ids=[attachment.id],
        )

    # def button_create_costing(self):
    #     for rec in self:
    #         current_stage = rec.sales_stage_id
    #         next_stage = rec.env['sales.stage'].search([
    #              ('is_costing', '=', True),
    #             # ('sequence', '>', current_stage.sequence)
    #         ], order='sequence', limit=1)
    #         if next_stage and rec.env.user in current_stage.user_ids:
    #             # rec._create_history_data('approval', current_stage, next_stage)
    #             rec.sales_stage_id = next_stage.id
    #             rec.is_initial_stage = False
    #         elif next_stage and not rec.env.user in current_stage.user_ids:
    #             raise UserError("You are not allowed to approve this stage!")

    def check_quotation(self):
        for rec in self:
            rec.sales_stage_id = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)

    def approve_quotation(self):
        for rec in self:
            current_stage = rec.sales_stage_id
            next_stage = rec.env['sales.stage'].search([
                ('is_offering', '!=', True), ('is_costing', '!=', True), ('is_negotiation', '!=', True),
                ('is_done_stage', '!=', True),
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)
            # next_next_stage = rec.env['sales.stage'].search([
            #     ('is_offering', '!=', True), ('is_costing', '!=', True), ('is_negotiation', '!=', True),
            #     ('sequence', '>', next_stage.sequence)
            # ], order='sequence', limit=1)
            # # if not next_next_stage:
            # #     rec.is_approval_toggle = True
            if next_stage and rec.env.user in current_stage.user_ids:
                # rec._create_history_data('approval', current_stage, next_stage)
                rec.sales_stage_id = next_stage.id
            #     rec.state = 'confirmed'
            if not next_stage:
                rec.is_approval_toggle = True
                rec.sales_stage_id = self.env['sales.stage'].search([('is_offering', '=', True)], limit=1)
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")
            elif not next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage.")
            # else:
            #     rec._create_history_data('approval', current_stage, next_stage)
            #     rec.write({
            #         'is_approved': True,
            #         'state': 'approved'
            #     })

    def button_offer(self):

        for rec in self:
            self.ensure_one()
            template_id = self.env.ref('pasha_private_sale.notify_offer_mail_to_partners', raise_if_not_found=False)
            if not template_id:
                raise ValueError("The Email template is not found/set!")

            if not self.partner_id.email:
                raise UserError("No email address found for the customer.")

            report = self.env.ref('pasha_private_sale.pasha_private_sale_quotation')
            pdf_content, _ = report._render_qweb_pdf(report.id, [self.id])

            filename = f"{self.name}_Sales Quotation/Offer.pdf"
            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(pdf_content),
                'res_model': self._name,
                'res_id': self.id,
                'mimetype': 'application/pdf',
            })

            self.message_post(
                body=f"Offer Quotation for {self.partner_id.name} generated and attached on {fields.Date.today()}.",
                attachment_ids=[attachment.id],
            )

            ctx = {
                'default_model': self._name,
                'default_res_ids': self.ids,
                'default_use_template': True,
                'default_template_id': template_id.id,
                'default_composition_mode': 'comment',
                'default_email_to': self.partner_id.email,
                'default_attachment_ids': [(6, 0, [attachment.id])],
            }

            current_stage = rec.sales_stage_id
            next_stage = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)
            if next_stage and rec.env.user in current_stage.user_ids:
                # rec._create_history_data('approval', current_stage, next_stage)
                rec.sales_stage_id = next_stage.id
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")

            return {
                'type': 'ir.actions.act_window',
                'view_mode': 'form',
                'res_model': 'mail.compose.message',
                'target': 'new',
                'context': ctx,
            }

    def action_confirm(self):
        res = super(SaleOrder, self).action_confirm()
        for rec in self:
            rec.sales_stage_id = self.env.ref('pasha_private_sale.sales_stage_done_complete', raise_if_not_found=False)
            # Dynamically set the opportunity stage to 'won' if opportunity exists
            won_stage = self.env['crm.stage'].search([('is_won', '=', True)], limit=1)
            if rec.opportunity_id and won_stage:
                rec.opportunity_id.stage_id = won_stage.id
        return res

    def action_cancel(self):
        """Override action_cancel to reset sales stage and approval fields"""
        res = super(SaleOrder, self).action_cancel()
        for rec in self:
            # Reset to initial sales stage when cancelled
            initial_stage = self.env['sales.stage'].search([], order='sequence', limit=1)
            rec.write({
                'sales_stage_id': initial_stage.id if initial_stage else False,
                'is_to_be_approved': False,
                'is_approval_toggle': True,
                'is_initial_stage': True,
            })
        return res
    
    def action_revise_order(self):
        self.ensure_one()
        # Logic to create a revised order
        revised_order = self.copy({
            'name': f"{self.name} - 001",
            'state': 'draft',
            'is_revised': True,
            'parent_so_id': self.id,  # Link to the original order
        })
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'res_id': revised_order.id,
            'view_mode': 'form',
            'target': 'current',
        }


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    part_section = fields.Selection([
        ('Part-A', 'Part-A'),
        ('Part-B', 'Part-B'),
        ('Part-C', 'Part-C'),
        ('Part-D', 'Part-D'),
    ], string='Quot. Section', default='Part-A', required=True)
