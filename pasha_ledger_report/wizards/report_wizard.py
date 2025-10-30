from odoo import models, fields, api
from odoo.exceptions import UserError
import io
import base64

try:
    from xlsxwriter import Workbook
except ImportError:
    raise UserError('Please install xlsxwriter: pip install xlsxwriter')


class LedgerReportWizard(models.TransientModel):
    _name = 'ledger.report.wizard'
    _description = 'Ledger Report Wizard'

    date_from = fields.Date(string='Start Date', required=True)
    date_to = fields.Date(string='End Date', required=True)
    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True
    )

    report_type = fields.Selection([
        ('all', 'All'),
        ('customer', 'Customer'),
        ('vendor', 'Vendor')
    ], string='Report Type', default='all', required=True)

    def get_report_data(self):
        """Prepare the data for the Partner Ledger Report."""
        self.ensure_one()

        # Base partner domain
        domain = ['|', ('is_customer', '=', True), ('is_vendor', '=', True)]
        partners = self.env['res.partner'].search(domain)

        customer_data = []
        supplier_data = []

        for partner in partners:
            # Get account move lines for this partner
            aml = self.env['account.move.line'].search([
                ('partner_id', '=', partner.id),
                ('company_id', '=', self.company_id.id),
                ('date', '<=', self.date_to),
            ])

            # Compute balances
            opening_lines = aml.filtered(lambda l: l.date < self.date_from)
            debit_lines = aml.filtered(lambda l: self.date_from <= l.date <= self.date_to)

            opening_balance = sum(opening_lines.mapped('debit')) - sum(opening_lines.mapped('credit'))
            debit = sum(debit_lines.mapped('debit'))
            credit = sum(debit_lines.mapped('credit'))
            closing_balance = opening_balance + debit - credit

            # Append based on role
            if partner.is_customer and closing_balance < 0:
                customer_data.append({
                    'name': partner.name,
                    'opening': opening_balance,
                    'debit': debit,
                    'credit': credit,
                    'closing': closing_balance,
                })

            if partner.is_vendor and closing_balance > 0:
                supplier_data.append({
                    'name': partner.name,
                    'opening': opening_balance,
                    'debit': debit,
                    'credit': credit,
                    'closing': closing_balance,
                })

        # Totals
        total_customer = sum(d['closing'] for d in customer_data)
        total_supplier = sum(d['closing'] for d in supplier_data)

        # Filter by report_type
        if self.report_type == 'customer':
            supplier_data = []
            total_supplier = 0
        elif self.report_type == 'vendor':
            customer_data = []
            total_customer = 0
        # if 'all', keep both

        return {
            'company_name': self.company_id.display_name,
            'date_from': self.date_from,
            'date_to': self.date_to,
            'report_type': self.report_type,
            'customers': customer_data,
            'suppliers': supplier_data,
            'total_customer': total_customer,
            'total_supplier': total_supplier,
        }

    def print_report(self):
        return self.env.ref('pasha_ledger_report.ledger_report_action').report_action(self)

    def generate_excel_report(self):
        """Generate Excel report with beautiful modern colors."""
        self.ensure_one()

        # Get report data
        data = self.get_report_data()

        # Create Excel file in memory
        output = io.BytesIO()
        workbook = Workbook(output, {'in_memory': True})
        worksheet = workbook.add_worksheet('Partner Ledger')

        # Define formats with beautiful modern colors
        header_format = workbook.add_format({
            'bold': True,
            'font_size': 22,
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#2E5090',  # Deep Royal Blue
            'border': 1,
            'border_color': '#1a3561'
        })

        period_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'font_color': '#2C3E50',
            'align': 'left',
            'valign': 'vcenter',
            'bg_color': '#E8F4F8',  # Soft Sky Blue
            'border': 1,
            'border_color': '#B8D4E3'
        })

        column_header_format = workbook.add_format({
            'bold': True,
            'font_size': 11,
            'font_color': 'white',
            'bg_color': '#5DADE2',  # Bright Blue
            'border': 1,
            'border_color': '#3498DB',
            'align': 'center',
            'valign': 'vcenter'
        })

        section_header_format = workbook.add_format({
            'bold': True,
            'font_size': 13,
            'font_color': 'white',
            'bg_color': '#16A085',  # Teal/Turquoise
            'border': 1,
            'border_color': '#138D75',
            'align': 'left',
            'valign': 'vcenter'
        })

        total_format = workbook.add_format({
            'bold': True,
            'font_size': 11,
            'font_color': '#1A5490',
            'bg_color': '#D6EAF8',  # Light Blue
            'border': 1,
            'border_color': '#85C1E9',
            'align': 'left',
            'valign': 'vcenter'
        })

        amount_format = workbook.add_format({
            'num_format': '#,##0.00',
            'border': 1,
            'border_color': '#D5D8DC',
            'align': 'right',
            'font_color': '#34495E'
        })

        total_amount_format = workbook.add_format({
            'bold': True,
            'num_format': '#,##0.00',
            'bg_color': '#D6EAF8',  # Light Blue
            'border': 1,
            'border_color': '#85C1E9',
            'align': 'right',
            'font_color': '#1A5490'
        })

        text_format = workbook.add_format({
            'border': 1,
            'border_color': '#D5D8DC',
            'align': 'left',
            'valign': 'vcenter',
            'font_color': '#2C3E50'
        })

        # Alternate row format for better readability
        alt_row_format = workbook.add_format({
            'border': 1,
            'border_color': '#D5D8DC',
            'align': 'left',
            'valign': 'vcenter',
            'bg_color': '#F8F9FA',  # Very Light Gray
            'font_color': '#2C3E50'
        })

        alt_amount_format = workbook.add_format({
            'num_format': '#,##0.00',
            'border': 1,
            'border_color': '#D5D8DC',
            'align': 'right',
            'bg_color': '#F8F9FA',
            'font_color': '#34495E'
        })

        # Set column widths
        worksheet.set_column('A:A', 35)  # Partner Name
        worksheet.set_column('B:E', 18)  # Opening, Debit, Credit, Closing

        # Current row
        row = 0

        # Header
        worksheet.merge_range(row, 0, row, 4, 'Custom Partner Ledger Report', header_format)
        worksheet.set_row(row, 35)
        row += 1

        # Period info
        period_text = f"{data['company_name']} - Period: {data['date_from']} to {data['date_to']}"
        worksheet.merge_range(row, 0, row, 4, period_text, period_format)
        worksheet.set_row(row, 25)
        row += 1

        # Column headers
        worksheet.write(row, 0, 'Partner Name', column_header_format)
        worksheet.write(row, 1, 'Opening', column_header_format)
        worksheet.write(row, 2, 'Debit', column_header_format)
        worksheet.write(row, 3, 'Credit', column_header_format)
        worksheet.write(row, 4, 'Closing Balance', column_header_format)
        worksheet.set_row(row, 22)
        row += 1

        # Customer Balance Section
        if data['customers'] or self.report_type in ['all', 'customer']:
            worksheet.merge_range(row, 0, row, 4, 'Customer Balance', section_header_format)
            worksheet.set_row(row, 25)
            row += 1

            # Customer data with alternating row colors
            for idx, customer in enumerate(data['customers']):
                is_alt = idx % 2 == 1
                row_text_fmt = alt_row_format if is_alt else text_format
                row_amt_fmt = alt_amount_format if is_alt else amount_format

                worksheet.write(row, 0, customer['name'], row_text_fmt)
                worksheet.write(row, 1, customer['opening'] if customer['opening'] else '', row_amt_fmt)
                worksheet.write(row, 2, customer['debit'] if customer['debit'] else '', row_amt_fmt)
                worksheet.write(row, 3, customer['credit'] if customer['credit'] else '', row_amt_fmt)
                worksheet.write(row, 4, customer['closing'], row_amt_fmt)
                row += 1

            # Customer total
            worksheet.merge_range(row, 0, row, 3, 'Total Customer Balance', total_format)
            worksheet.write(row, 4, data['total_customer'], total_amount_format)
            worksheet.set_row(row, 22)
            row += 1

        # Supplier Balance Section
        if data['suppliers'] or self.report_type in ['all', 'vendor']:
            worksheet.merge_range(row, 0, row, 4, 'Supplier Balance', section_header_format)
            worksheet.set_row(row, 25)
            row += 1

            # Supplier data with alternating row colors
            for idx, supplier in enumerate(data['suppliers']):
                is_alt = idx % 2 == 1
                row_text_fmt = alt_row_format if is_alt else text_format
                row_amt_fmt = alt_amount_format if is_alt else amount_format

                worksheet.write(row, 0, supplier['name'], row_text_fmt)
                worksheet.write(row, 1, supplier['opening'] if supplier['opening'] else '', row_amt_fmt)
                worksheet.write(row, 2, supplier['debit'] if supplier['debit'] else '', row_amt_fmt)
                worksheet.write(row, 3, supplier['credit'] if supplier['credit'] else '', row_amt_fmt)
                worksheet.write(row, 4, supplier['closing'], row_amt_fmt)
                row += 1

            # Supplier total
            worksheet.merge_range(row, 0, row, 3, 'Total Supplier Balance', total_format)
            worksheet.write(row, 4, data['total_supplier'], total_amount_format)
            worksheet.set_row(row, 22)
            row += 1

        # Close workbook
        workbook.close()
        output.seek(0)

        # Create attachment
        filename = f"Partner_Ledger_{data['date_from']}_to_{data['date_to']}.xlsx"
        attachment = self.env['ir.attachment'].create({
            'name': filename,
            'type': 'binary',
            'datas': base64.b64encode(output.read()),
            'store_fname': filename,
            'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        })

        # Return download action
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }