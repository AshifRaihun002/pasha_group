from odoo import models, fields, api
from odoo.api import readonly
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta


class SalesReportWizard(models.TransientModel):
    _name = 'sales.delivery.report.wizard'
    _description = 'Sales Delivery Report Wizard'

    # from_date = fields.Date(string='From Date', required=True)
    # to_date = fields.Date(string='To Date', required=True)
    year_ids = fields.Many2many('delivery.report.year', string='Years', required=True)
    product_ids = fields.Many2many('product.product', string='Products', required=True)
    project_ids = fields.Many2many('project.project', string='Projects')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company,
                                 readonly=True)

    @api.onchange('product_ids')
    def _onchange_product_ids(self):
        if self.product_ids:
            project_ids = self.env['sale.order.line'].sudo().search([
                ('product_id', 'in', self.product_ids.ids),
                ('order_id.state', 'in', ['sale', 'done']),
                ('order_id.company_id', '=', self.company_id.id)
            ]).mapped('order_id.project_id')

            self.project_ids = project_ids
        else:
            self.project_ids = False

    def get_detailed_report_data(self):
        result = defaultdict(lambda: defaultdict(list))
        SaleOrderLine = self.env['sale.order.line'].sudo()
        StockPickingLine = self.env['stock.picking.inspection.line'].sudo()

        for year in self.year_ids:
            year_start = datetime(year.date_from.year, 1, 1)
            year_end = datetime(year.date_to.year, 12, 31, 23, 59, 59)

            for product in self.product_ids:
                for project in self.project_ids:
                    domain = [
                        ('product_id', '=', product.id),
                        ('order_id.state', 'in', ['sale', 'done']),
                        ('order_id.project_id', '=', project.id),
                        ('order_id.date_order', '>=', year_start),
                        ('order_id.date_order', '<=', year_end),
                    ]
                    lines = SaleOrderLine.search(domain)

                    inspection_domain = [
                        ('product_id', '=', product.id),
                        ('sale_stock_picking_id.state', 'in', ['sale', 'done']),
                        ('sale_stock_picking_id.origin', '=', lines.order_id.name),
                    ]

                    inspection_lines = StockPickingLine.search(inspection_domain)

                    contract_qty = sum(lines.mapped('product_uom_qty'))
                    delivered_qty = sum(lines.mapped('qty_delivered'))
                    inspected_pass_qty = sum(inspection_lines.mapped('inspected_pass_qty'))

                    if contract_qty or delivered_qty:
                        first_line = lines[0]
                        contract_date = first_line.order_id.date_order.strftime(
                            '%d/%m/%Y') if first_line.order_id.date_order else ''
                        last_delivery_date = first_line.order_id.commitment_date.strftime(
                            '%d/%m/%Y') if first_line.order_id.commitment_date else ''

                        result[year.name][product.display_name].append({
                            'project_name': project.name,
                            'contract_date': contract_date,
                            'last_delivery_date': last_delivery_date,
                            'contract_qty': contract_qty,
                            # 'inspection_completed': delivered_qty,
                            'inspection_completed': inspected_pass_qty,
                            'delivered': delivered_qty,
                            'remaining_qty': contract_qty - delivered_qty,
                        })

        return {
            'report_data': {year: dict(products) for year, products in result.items()},
            'company': self.company_id.name,
        }

    def download_excel_action(self):
        report = self.env.ref("sales_delivery_report.pasha_sales_order_delivery_report_xl_action")
        data = self.get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action