import base64
import io
import xlsxwriter

from ..utils.get_error_details import raise_detailed_error as error_details

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class MonthlyProcurementReportWizard(models.TransientModel):
    _name = 'monthly.procurement.summary.wizard'
    _description = 'Monthly Procurement Summary'

    from_date = fields.Date(string="From Date", required=True)
    to_date = fields.Date(string="To Date", required=True)

    def prepare_xls_data(self):
        try:
            PurchaseOrder = self.env['purchase.order']

            if not (self.from_date and self.to_date):
                raise UserError(_("Select From Date and To Date."))

            # Build domain
            domain = [
                ('date_order', '>=', self.from_date),
                ('date_order', '<=', self.to_date),
            ]
            po_obj_list = PurchaseOrder.search(domain, order='id desc')
            return po_obj_list

        except Exception as e:
            error_details(e)

    def generate_xlsx_report(self):
        datas = self.prepare_xls_data()

        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})

        self.prepare_xlsx_report_sheet(workbook, datas)

        workbook.close()
        output.seek(0)
        output.read()
        attachment_id = self.env['ir.attachment'].create([{
            'name': f"{_('Monthly Procurement Summary')}",
            'datas': base64.encodebytes(output.getvalue())
        }])

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    @staticmethod
    def _header_format(workbook):
        """Header format for the XLSX report."""
        header_format = workbook.add_format({
            'bold': True,
            'font_size': 12,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#87CEEB',  # Sky blue background
            'border': 1
        })
        return header_format

    @staticmethod
    def _title_format(workbook):
        """Title format for the XLSX report."""
        title_format = workbook.add_format({
            'bold': True,
            'font_size': 14,
            'align': 'center',
            'valign': 'vcenter',
            'bg_color': '#FFFF00',  # Yellow background
            'border': 1
        })
        return title_format

    def prepare_xlsx_report_sheet(self, workbook, data):
        try:
            worksheet = workbook.add_worksheet('Procurement Summary')

            # Title
            worksheet.merge_range(0, 0, 0, 1, 'Monthly/Yearly Procurement Summary', self._title_format(workbook))

            # Headers
            headers = ['Category', 'Amount (BDT)']
            for col_num, header in enumerate(headers):
                worksheet.write(1, col_num, header, self._header_format(workbook))

            # Group totals by category
            category_totals = {}
            for po in data:
                for line in po.order_line:
                    category = line.product_id.categ_id.name or 'Uncategorized'
                    subtotal = line.price_subtotal  # line amount (without tax)
                    category_totals[category] = category_totals.get(category, 0.0) + subtotal

            # Write rows
            row = 2
            grand_total = 0.0
            for category, total in category_totals.items():
                worksheet.write(row, 0, category)
                worksheet.write_number(row, 1, total)
                grand_total += total
                row += 1

            # Grand Total row
            worksheet.write(row, 0, "Grand Total", self._header_format(workbook))
            worksheet.write_number(row, 1, grand_total, self._header_format(workbook))

            # Adjust column widths
            worksheet.set_column(0, 0, 30)  # Category column wider
            worksheet.set_column(1, 1, 20)  # Amount column

        except Exception as e:
            error_details(e)


