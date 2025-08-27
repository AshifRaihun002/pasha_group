# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class SalesCollectionReportWizard(models.TransientModel):
    _name = 'sales.collection.report.wizard'
    _description = 'Sales Collection Report Wizard'

    date_from = fields.Date(
        string='From Date',
        required=True,
        default=fields.Date.context_today
    )
    date_to = fields.Date(
        string='To Date',
        required=True,
        default=fields.Date.context_today
    )
    customer_ids = fields.Many2many(
        'res.partner',
        'sales_collection_customer_rel',
        'wizard_id',
        'partner_id',
        string='Customers',
        domain=[('is_company', '=', True), ('customer_rank', '>', 0)],
        help="Leave empty to include all customers"
    )
    salesperson_ids = fields.Many2many(
        'res.users',
        'sales_collection_salesperson_rel',
        'wizard_id',
        'user_id',
        string='Salespersons',
        domain=[('share', '=', False)],
        help="Leave empty to include all salespersons"
    )
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for record in self:
            if record.date_from > record.date_to:
                raise UserError(_('From Date cannot be greater than To Date.'))

    def action_print_excel_report(self):
        """Generate Excel report for sales collection"""
        self.ensure_one()

        # Prepare data for the report
        data = {
            'date_from': self.date_from,
            'date_to': self.date_to,
            'customer_ids': self.customer_ids.ids if self.customer_ids else [],
            'salesperson_ids': self.salesperson_ids.ids if self.salesperson_ids else [],
            'company_id': self.company_id.id,
        }

        # def download_ppl_customer_delivery_xlsx(self):
        # report = self.env.ref("sales_delivery_report.sales_collection_excel_report")
        # data = self.get_customer_project_report_data()
        # action = report.report_action(self, data=data)
        # action.update({'close_on_report_download': True})
        # return action

        return {
            'type': 'ir.actions.report',
            'report_name': 'sales_delivery_report.sales_collection_excel_report',
            'report_type': 'xlsx',
            'data': data,
            'context': self.env.context,
        }

    def _get_sales_collection_data(self):
        """Fetch sales and collection data based on filters"""
        domain = [
            ('date_order', '>=', self.date_from),
            ('date_order', '<=', self.date_to),
            ('state', 'in', ['sale', 'done']),
            ('company_id', '=', self.company_id.id),
        ]

        # Add customer filter
        if self.customer_ids:
            domain.append(('partner_id', 'in', self.customer_ids.ids))

        # Add salesperson filter
        if self.salesperson_ids:
            domain.append(('user_id', 'in', self.salesperson_ids.ids))

        # Get sale orders
        sale_orders = self.env['sale.order'].search([], order='date_order desc, partner_id')

        # Prepare data structure
        report_data = []

        for order in sale_orders:
            # Get invoice information
            invoices = order.invoice_ids.filtered(lambda inv: inv.state == 'posted')
            invoice_amount = sum(invoices.mapped('amount_total'))

            # Get payment information
            payments = self.env['account.payment'].search([
                ('partner_id', '=', order.partner_id.id),
                ('date', '>=', self.date_from),
                ('date', '<=', self.date_to),
                ('state', '=', 'paid'),
                ('payment_type', '=', 'inbound'),
            ])

            collection_amount = sum(payments.mapped('amount'))
            due_amount = invoice_amount - collection_amount

            # Get latest payment date
            latest_payment_date = ''
            if payments:
                latest_payment_date = max(payments.mapped('date'))

            order_data = {
                'sl_no': len(report_data) + 1,
                'client_name': order.partner_id.name,
                'order_ref': order.name,
                'order_date': order.date_order,
                'description': ', '.join(order.order_line.mapped('product_id.name')[:3]),  # First 3 products
                'sale_amount': order.amount_total,
                'collection_amount': collection_amount,
                'collection_date': latest_payment_date,
                'due_amount': due_amount if due_amount > 0 else 0,
                'salesperson': order.user_id.name if order.user_id else '',
                # 'state': dict(order._fields['state'].selection).get(order.state, ''),
                'state': order.state,
                'remarks': order.note or '',
            }
            report_data.append(order_data)

        return report_data

