from odoo import models, fields,api


class LDReportWizard(models.TransientModel):
    _name = 'ld.report.wizard'
    _description = 'LD Calculation Wizard'

    project_id = fields.Many2one('project.project', required=True)
    product_ids = fields.Many2many('product.product', required=True,
                                   domain="[('id', 'in', product_domain_ids)]")
    # date_from = fields.Date(string="Delivery Schedule From", required=True)
    # date_to = fields.Date(string="Delivery Schedule To", required=True)
    # company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company, required=True)
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self._context.get('allowed_company_ids', []), required=True)

    product_domain_ids = fields.Many2many('product.product', compute="_compute_product_domain_ids", store=False)

    @api.onchange('project_id')
    def _compute_product_domain_ids(self):
        if not self.project_id:
            self.product_domain_ids = [(5, 0, 0)]
            return

        order_lines = self.env['sale.order.line'].search([
            ('order_id.project_id', '=', self.project_id.id),
            ('order_id.state', 'in', ['sale']),
        ])
        product_ids = order_lines.mapped('product_id').ids
        self.product_domain_ids = [(6, 0, product_ids)]

    def download_ld_xlsx_report(self):
        report = self.env.ref("sales_delivery_report.ld_project_report_xlsx")
        action = report.report_action(self)
        action.update({'close_on_report_download': True})
        return action
