from odoo import models, fields

class LDReportWizard(models.TransientModel):
    _name = 'ld.report.wizard'
    _description = 'LD Calculation Wizard'

    project_id = fields.Many2one('project.project', required=True)
    product_id = fields.Many2one('product.product', required=True)
    delivery_date = fields.Date(string="Contractual Delivery Date", required=True)

    def download_ld_xlsx_report(self):
        report = self.env.ref("sales_delivery_report.ld_project_report_xlsx")
        # data = self.get_customer_project_report_data()
        action = report.report_action(self)
        action.update({'close_on_report_download': True})
        return action