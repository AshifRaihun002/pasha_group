from odoo import models, fields, api
from odoo.exceptions import ValidationError
from collections import defaultdict
from datetime import datetime, timedelta
from odoo.tools.date_utils import get_fiscal_year


class SalesReportWizard(models.TransientModel):
    _name = 'sales.delivery.report.wizard'
    _description = 'Sales Delivery Report'

    def _default_from_date(self):
        """Default from_date to current fiscal year start"""
        fiscal_start, fiscal_end = get_fiscal_year(fields.Date.today())
        return fiscal_start

    def _default_to_date(self):
        """Default to_date to current fiscal year end"""
        fiscal_start, fiscal_end = get_fiscal_year(fields.Date.today())
        return fiscal_end

    from_date = fields.Date(string='From Date', required=True, default=_default_from_date)
    to_date = fields.Date(string='To Date', required=True, default=_default_to_date)
    product_ids = fields.Many2many('product.product', string='Products', required=True)
    project_ids = fields.Many2many('project.project', string='Projects')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)
    project_ids = fields.Many2many(
        'project.project',
        string='Projects',
        domain="[('company_id', '=', company_id)]",
        help="If left empty, report will include all projects for the selected company."
    )

    @api.onchange('product_ids', 'company_id')
    def _onchange_product_ids(self):
        """Filter project_ids dynamically based on selected products and company."""
        if self.product_ids:
            project_ids = self.env['sale.order.line'].sudo().search([
                ('product_id', 'in', self.product_ids.ids),
                ('order_id.state', 'in', ['sale', 'done']),
                ('order_id.company_id', '=', self.company_id.id),
                ('order_id.project_id', '!=', False),
            ]).mapped('order_id.project_id')
            self.project_ids = project_ids # need comment not to be auto selected of all filtered project
            return {'domain': {'project_ids': [('id', 'in', project_ids.ids)]}}
        else:
            all_projects = self.env['project.project'].search([('company_id', '=', self.company_id.id)])
            return {'domain': {'project_ids': [('id', 'in', all_projects.ids)]}}

    def _get_fiscal_year_periods(self):
        """Generate fiscal year periods between from_date and to_date"""
        periods = {}
        current_date = self.from_date

        while current_date <= self.to_date:
            # Get fiscal year for current date using get_fiscal_year utility
            fiscal_start, fiscal_end = get_fiscal_year(current_date)

            # Determine the actual start and end dates for this period
            period_start = max(self.from_date, fiscal_start)
            period_end = min(self.to_date, fiscal_end)

            # Create period key
            start_month = period_start.strftime('%B').lower()
            start_year = period_start.year
            end_month = period_end.strftime('%B').lower()
            end_year = period_end.year

            if start_year == end_year and start_month == end_month:
                period_key = f"{start_month}{start_year}"
            elif start_year == end_year:
                period_key = f"{start_month}{start_year}-{end_month}{end_year}"
            else:
                period_key = f"{start_month}{start_year}-{end_month}{end_year}"

            periods[period_key] = {
                'start_date': period_start,
                'end_date': period_end,
                'fiscal_year': f"FY{fiscal_start.year}-{fiscal_end.year}"
            }

            # Move to next fiscal year
            current_date = fiscal_end + timedelta(days=1)

        return periods

    def get_detailed_report_data(self):
        result = defaultdict(lambda: defaultdict(list))
        SaleOrderLine = self.env['sale.order.line'].sudo()
        Delivery_schedule_line = self.env['sale.delivery.schedule'].sudo()
        StockPickingLine = self.env['stock.picking.inspection.line'].sudo()

        # Get fiscal year periods
        periods = self._get_fiscal_year_periods()
        projects = self.project_ids or self.env['project.project'].search([('company_id', '=', self.company_id.id)])

        for period_key, period_data in periods.items():
            period_start = datetime.combine(period_data['start_date'], datetime.min.time())
            period_end = datetime.combine(period_data['end_date'], datetime.max.time())

            for product in self.product_ids:
                # for project in self.project_ids:
                for project in projects:
                    domain = [
                        ('product_id', '=', product.id),
                        ('order_id.state', 'in', ['sale', 'done']),
                        ('order_id.project_id', '=', project.id),
                        ('order_id.date_order', '>=', period_start),
                        ('order_id.date_order', '<=', period_end),
                    ]

                    lines = SaleOrderLine.search(domain)

                    schedule_domain = [
                        ('sale_order_id.order_line.product_id', '=', product.id),
                        ('sale_order_id.state', 'in', ['sale', 'done']),
                        ('sale_order_id.project_id', '=', project.id),
                        ('sale_order_id.date_order', '>=', period_start),
                        ('sale_order_id.date_order', '<=', period_end),
                    ]
                    delivery_schedule_lines = Delivery_schedule_line.search(schedule_domain)

                    inspection_domain = [
                        ('product_id', '=', product.id),
                        ('sale_stock_picking_id.state', 'in', ['sale', 'done']),
                        ('sale_stock_picking_id.origin', 'in', lines.mapped('order_id.name')),
                    ]
                    inspection_lines = StockPickingLine.search(inspection_domain)

                    contract_qty = sum(lines.mapped('product_uom_qty'))
                    delivered_qty = sum(lines.mapped('qty_delivered'))
                    inspected_pass_qty = sum(inspection_lines.mapped('inspected_pass_qty'))

                    contract_date = ''
                    last_delivery_date = ''
                    last_delivery_date_100 = ''
                    product_unit_id = ''

                    if contract_qty or delivered_qty:
                        first_line = lines[:1]
                        contract_date = first_line.order_id.date_order.strftime(
                            '%d/%m/%Y') if first_line and first_line.order_id.date_order else ''

                        if len(delivery_schedule_lines) >= 1:
                            if len(delivery_schedule_lines) == 1:
                                first_schedule_line = delivery_schedule_lines[:1]
                                last_delivery_date_100 = first_schedule_line.delivery_date.strftime(
                                    '%d/%m/%Y') if first_schedule_line and first_schedule_line.delivery_date else ''
                                product_unit_id = lines[:1].product_uom.name

                            else:
                                first_schedule_line = delivery_schedule_lines[:1]
                                last_delivery_date = first_schedule_line.delivery_date.strftime(
                                    '%d/%m/%Y') if first_schedule_line and first_schedule_line.delivery_date else ''

                                first_schedule_line = delivery_schedule_lines[-1]
                                last_delivery_date_100 = first_schedule_line.delivery_date.strftime(
                                    '%d/%m/%Y') if first_schedule_line and first_schedule_line.delivery_date else ''
                                product_unit_id = lines[-1].product_uom.name

                    result[period_key][product.display_name].append({
                        'project_name': project.name,
                        'contract_date': contract_date,
                        'last_delivery_date': last_delivery_date,
                        'last_delivery_date_100': last_delivery_date_100,
                        'contract_qty': contract_qty,
                        'product_unit_id': product_unit_id,
                        'inspection_completed': inspected_pass_qty,
                        'delivered': delivered_qty,
                        'remaining_qty': contract_qty - delivered_qty,
                    })

        return {
            'report_data': {period: dict(products) for period, products in result.items()},
            'company': self.company_id.name,
            'product_unit_id': product_unit_id
        }

    def download_excel_action(self):
        report = self.env.ref("sales_delivery_report.pasha_sales_order_delivery_report_xl_action")
        data = self.get_detailed_report_data()
        action = report.report_action(self, data)
        action.update({'close_on_report_download': True})
        return action
