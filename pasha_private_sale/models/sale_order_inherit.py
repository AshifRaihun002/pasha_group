from odoo import fields, models
import base64


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    project_id = fields.Many2one('project.project', string='Project')
    contact_number = fields.Char(related='partner_id.phone', string='Contact Number', readonly=True)
    is_private_sale = fields.Boolean(string='Is Private Sale')
    is_tender_sale = fields.Boolean(string='Is Tender Sale')
    tender_reference = fields.Char(string='Tender Reference')
    is_outside_manufacture = fields.Boolean(string='Is Outside Manufacture')
    name_of_outside_manufacture = fields.Char(string='Name of Outside Manufacture')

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
