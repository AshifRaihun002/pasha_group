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
        default=lambda self: self.env['sales.stage'].search([
                    ('is_offering', '!=', True), ('is_costing', '!=', True), ('is_negotiation', '!=', True),
                    # ('sequence', '>', current_stage.sequence)
                ], order='sequence', limit=1), copy=False,
        tracking=True
    )
    stage_history_ids = fields.One2many('sales.stage.history', 'sale_order_id', string='Stage Approval History', readonly=True)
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
    is_approval_toggle = fields.Boolean(string='Is Approved', default=False, copy=False)
    is_initial_stage = fields.Boolean(string='Initial Stage', default=True, copy=False)

    quotation_selection_id = fields.One2many('quotation.selection.description', 'sale_order_id')
    quotation_title = fields.Char(string='Quotation Title', required=True, default='Quotation')
    is_general_sales = fields.Boolean(string='General Sales', default=False, copy=False)
    is_revised = fields.Boolean(string='Is Revised', default=False, copy=False)
    parent_so_id = fields.Many2one('sale.order', string='Parent Sales Order', ondelete='cascade')
    warranty_days = fields.Integer(string='Warranty (Days)')
    last_payment_date = fields.Date(
        string='Last Day of Payment',
        help='Last date for payment to be made'
    )

    # First Page Content Fields
    offer_subject = fields.Char(
        string='Subject',
        default='Offer for Supply, Installation, Testing & Commissioning',
        help='Subject line for the offer letter'
    )
    offer_body_intro = fields.Html(
        string='Introduction',
        default=lambda self: self._get_default_intro(),
        help='Introduction paragraph for the offer letter'
    )
    offer_terms_conditions = fields.Html(
        string='Terms & Conditions',
        default=lambda self: self._get_default_terms(),
        help='Terms and conditions for the offer'
    )
    offer_footer_text = fields.Html(
        string='Footer Text',
        default='Thanking you and assuring you of our best attention at all times.',
        help='Closing text before signature'
    )
    # Purchase Order simple tracking fields (visible only for Private Sale and group)
    client_po_number = fields.Char(string="Client's PO Number", help="Client official PO/WO number", tracking=False)
    client_po_issue_date = fields.Date(string='PO Issue Date')
    client_po_attachment = fields.Binary(string='Scanned Copy of PO')
    client_po_attachment_name = fields.Char(string='PO Filename')
    client_po_approved_total_value = fields.Monetary(string='Approved Total Value', currency_field='currency_id')
    client_po_payment_terms_reference = fields.Text(string='Payment Terms Reference')
    client_po_delivery_date = fields.Date(string='Delivery Date (as per PO)')
    client_po_status = fields.Selection([
        ('received', 'Received'),
        ('awaiting_approval', 'Awaiting Final Approval')
    ], string='PO Status', default='received')


    @api.constrains('order_line')
    def _check_order_line_existence(self):
        for order in self:
            if not order.order_line:
                raise UserError(_("No Order Line is added. Hence, You cannot create an empty Sale Order!"))
        return True

    def _create_stage_history(self, previous_stage_id=False, notes=''):
        """Create a history record for stage change"""
        self.ensure_one()
        if self.sales_stage_id:
            self.env['sales.stage.history'].create({
                'sale_order_id': self.id,
                'stage_id': self.sales_stage_id.id,
                'previous_stage_id': previous_stage_id.id if previous_stage_id else False,
                'approved_by': self.env.user.id,
                'approve_date': fields.Datetime.now(),
                'notes': notes,
            })

    @api.model_create_multi
    def create(self, vals_list):
        """Override create to log initial stage"""
        records = super(SaleOrder, self).create(vals_list)
        for record in records:
            if record.sales_stage_id:
                record._create_stage_history(notes='Initial stage on order creation')
        return records

    def write(self, vals):
        """Override write to track stage changes"""
        # Track stage changes before write
        stage_changes = {}
        if 'sales_stage_id' in vals and vals.get('sales_stage_id'):
            for record in self:
                if record.sales_stage_id and record.sales_stage_id.id != vals['sales_stage_id']:
                    stage_changes[record.id] = record.sales_stage_id

        # Perform the write
        res = super(SaleOrder, self).write(vals)

        # Create history records after successful write
        if 'sales_stage_id' in vals and vals.get('sales_stage_id'):
            for record in self:
                if record.id in stage_changes:
                    record._create_stage_history(
                        previous_stage_id=stage_changes[record.id],
                        notes='Stage changed'
                    )

        return res

    def _get_default_intro(self):
        """Default introduction text for offer letter"""
        return """<p>Dear Sir,</p>
<p><br/></p>
<p>We are very proud and pleased to introduce <strong>{company_name}</strong> a Sister Concern of PASHA GROUP. 
We are one of the leading manufacturers and suppliers of Transformers, Switchgear, and other electrical equipment in Bangladesh.</p>
<p><br/></p>
<p>We are pleased to submit our offer for the Supply, Installation, Testing, and Commissioning as per your requirements.</p>"""

    def _get_default_terms(self):
        """Default terms and conditions for offer letter"""
        return """<h4><u>Terms &amp; Conditions:</u></h4>
<ol>
<li><strong>Price:</strong> Our price is Including of VAT &amp; AIT.</li>
<li><strong>Payment:</strong>
<ul style="list-style: lower-alpha;">
<li>50% of total value will be paid as advance with work order.</li>
<li>40% will be paid after satisfactory inspection at our factory.</li>
<li>10% will be paid after commissioning within 01 Month.</li>
</ul>
</li>
<li><strong>Offer Validity:</strong> 30 (Thirty) days from the date of offering.</li>
<li><strong>Time of Delivery:</strong> 35 days from the date of signing the work order.</li>
<li><strong>Warranty:</strong> Standard warranty for 12 months from delivery.</li>
</ol>"""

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

    def action_direct_confirm(self):
        self.action_confirm()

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
            if not next_stage and rec.env.user in current_stage.user_ids:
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

            # Validate user permissions before opening wizard
            current_stage = rec.sales_stage_id
            next_stage = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)
            if next_stage and rec.env.user not in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")

            ctx = {
                'default_model': self._name,
                'default_res_ids': self.ids,
                'default_use_template': True,
                'default_template_id': template_id.id,
                'default_composition_mode': 'comment',
                'default_partner_ids': [(6, 0, [self.partner_id.id])] if self.partner_id else [],
                'default_attachment_ids': [(6, 0, [attachment.id])],
                'is_offer_wizard': True,  # Flag to identify this is the offer wizard
                'active_model': self._name,
                'active_ids': self.ids,
            }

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
        ('Part-E', 'Part-E'),
        ('Part-F', 'Part-F'),
        ('Part-G', 'Part-G'),
        ('Part-H', 'Part-H'),
        ('Part-I', 'Part-I'),
        ('Part-J', 'Part-J'),
        ('Part-K', 'Part-K'),
        ('Part-L', 'Part-L'),
        ('Part-M', 'Part-M'),
        ('Part-N', 'Part-N'),
        ('Part-O', 'Part-O'),
        ('Part-P', 'Part-P'),
        ('Part-Q', 'Part-Q'),
        ('Part-R', 'Part-R'),
        ('Part-S', 'Part-S'),
        ('Part-T', 'Part-T'),
        ('Part-U', 'Part-U'),
        ('Part-V', 'Part-V'),
        ('Part-W', 'Part-W'),
        ('Part-X', 'Part-X'),
        ('Part-Y', 'Part-Y'),
        ('Part-Z', 'Part-Z'),
    ], string='Quot. Section', default='Part-A', required=True)
