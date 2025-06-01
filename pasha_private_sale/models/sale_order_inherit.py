from odoo import fields, models
import base64
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    project_id = fields.Many2one('project.project', string='Project')
    contact_number = fields.Char(related='partner_id.phone', string='Contact Number', readonly=True)
    is_private_sale = fields.Boolean(string='Is Private Sale')
    # is_tender_sale = fields.Boolean(string='Is Tender Sale')
    tender_reference = fields.Char(string='Tender Reference')
    is_outside_manufacture = fields.Boolean(string='Is Outside Manufacture')
    name_of_outside_manufacture = fields.Char(string='Name of Outside Manufacture')
    sales_stage_id = fields.Many2one(
        'sales.stage',
        string='Sales Stage',
        default=lambda self: self.env['sales.stage'].search([], order='sequence', limit=1)
    )
    is_offering = fields.Boolean(related='sales_stage_id.is_offering')
    is_negotiation = fields.Boolean(related='sales_stage_id.is_negotiation')
    is_costing = fields.Boolean(related='sales_stage_id.is_costing')
    is_to_be_approved = fields.Boolean(string='Is To Be Approved')
    is_approval_toggle = fields.Boolean(string='Is Approved', default=True)
    is_initial_stage = fields.Boolean(string='Initial Stage', default=True)

    quotation_selection_id = fields.One2many('quotation.selection.description', 'sale_order_id')
    quotation_title = fields.Char(string='Quotation Title', required=True, default='Quotation')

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
                ('sequence', '>', current_stage.sequence)
            ], order='sequence', limit=1)
            next_next_stage = rec.env['sales.stage'].search([
                ('is_offering', '!=', True), ('is_costing', '!=', True), ('is_negotiation', '!=', True),
                ('sequence', '>', next_stage.sequence)
            ], order='sequence', limit=1)
            # if not next_next_stage:
            #     rec.is_approval_toggle = True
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
            current_stage = rec.sales_stage_id
            next_stage = self.env['sales.stage'].search([('is_negotiation', '=', True)], limit=1)
            if next_stage and rec.env.user in current_stage.user_ids:
                # rec._create_history_data('approval', current_stage, next_stage)
                rec.sales_stage_id = next_stage.id
            elif next_stage and not rec.env.user in current_stage.user_ids:
                raise UserError("You are not allowed to approve this stage!")


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    part_section = fields.Selection([
        ('Part-A', 'Part-A'),
        ('Part-B', 'Part-B'),
        ('Part-C', 'Part-C'),
        ('Part-D', 'Part-D'),
    ], string='Quot. Section', default='Part-A', required=True)
