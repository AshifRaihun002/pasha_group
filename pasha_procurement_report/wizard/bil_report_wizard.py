import io
import base64
import xlsxwriter
import calendar
from datetime import datetime, timedelta

from odoo import models, fields, api, _


class BillReportWizard(models.TransientModel):
    _name = 'bill.report.wizard'
    _description = 'Bill Report Wizard'

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    vendor_ids = fields.Many2many('res.partner', sting='Supplier')
    product_ids = fields.Many2many('product.product', sting='Product')
    category_ids = fields.Many2many('product.category', sting='Product Category')
    bill_ids = fields.Many2many('account.move', sting='Bill Ref')
    bill_type = fields.Selection(
        [
            ("bill_summary", "Bill Summary"),
            ("bill_detail", "Bill Detail"),
        ], default="bill_summary", string="Bill Type"
    )

    def print_xl(self):
        """Generate the XLSX report and return it."""
        datas = self.get_report_data()
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet('Bill Report')

        self.generate_xlsx_report(datas, sheet, workbook)
        workbook.close()
        output.seek(0)

        attachment_id = self.env['ir.attachment'].sudo().create({
            'name': f"Bill_Purchase_Report_{fields.Date.today()}.xlsx",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def get_report_data(self):
        """Fetch filtered bill data for summary report."""
        domain = [('move_type', '=', 'in_invoice'), ('state', '=', 'posted')]

        if self.start_date:
            domain.append(('invoice_date', '>=', self.start_date))
        if self.end_date:
            domain.append(('invoice_date', '<=', self.end_date))
        if self.vendor_ids:
            domain.append(('partner_id', 'in', self.vendor_ids.ids))
        if self.bill_ids:
            domain.append(('id', 'in', self.bill_ids.ids))

        bills = self.env['account.move'].search(domain)
        data = {}

        for bill in bills:
            vendor = bill.partner_id.name or "Unknown Vendor"
            for line in bill.invoice_line_ids:
                if self.product_ids and line.product_id.id not in self.product_ids.ids:
                    continue
                if self.category_ids and line.product_id.categ_id.id not in self.category_ids.ids:
                    continue

                product = line.product_id.name or "Unknown Product"
                data.setdefault(product, {})
                data[product].setdefault(vendor, [])

                # Fetch related picking (via PO or stock moves)
                picking = line.purchase_order_id.picking_ids.filtered(lambda p: p.state == 'done')[:1]
                challan_no = picking.name if picking else ""
                move_line = picking.move_ids_without_package.filtered(
                    lambda m: m.product_id == line.product_id
                )[:1]
                challan_qty = move_line.quantity if move_line else 0.0

                data[product][vendor].append({
                    'bill_ref': bill.ref or bill.name,
                    'bill_date': bill.invoice_date.strftime('%d-%m-%Y') if bill.invoice_date else '',
                    'challan_no': challan_no,
                    'challan_qty': challan_qty,
                    'bill_qty': line.quantity,
                    'unit_rate': line.price_unit,
                    'subtotal': line.price_subtotal,
                })
        return data

    def generate_xlsx_report(self, datas, sheet, workbook):
        # === Styles ===
        title_format = workbook.add_format({'bold': True, 'font_size': 14, 'align': 'center'})
        header_format = workbook.add_format({'bold': True, 'align': 'center', 'border': 1, 'bg_color': '#DCE6F1'})
        bold_center = workbook.add_format({'bold': True, 'align': 'center', 'border': 1})
        bold_right = workbook.add_format({'bold': True, 'align': 'right', 'border': 1})
        normal_center = workbook.add_format({'align': 'center', 'border': 1})
        normal_right = workbook.add_format({'align': 'right', 'border': 1})
        normal_left = workbook.add_format({'align': 'left', 'border': 1})
        bold_text = workbook.add_format({'bold': True, 'border': 1})

        sheet.set_column('A:A', 20)
        sheet.set_column('B:B', 20)
        sheet.set_column('C:I', 12)


        # === Table Header ===
        if self.bill_type == "bill_summary":
            headers = ["Material Name", "Vendor Name", "Bill No.", "Bill Date", "Bill Qty", "Unit Rate", "Subtotal"]
        else:
            headers = ["Material Name", "Vendor Name", "Bill No.", "Bill Date", "Challan No.", "Challan Qty",
                       "Bill Qty", "Unit Rate", "Subtotal"]

        # === Header Title ===
        company_name = self.env.company.name
        row = 0
        sheet.merge_range(row, 0, row, len(headers)-1, company_name, title_format)
        row += 1
        if self.bill_type == 'bill_summary':
            sheet.merge_range(row, 0, row, 6, "Bill Summary Report", title_format)
        else:
            sheet.merge_range(row, 0, row, 8, "Bill Detailed Report", title_format)
        row += 2

        # === Date & Filters ===
        if self.start_date and self.end_date:
            sheet.write(row, 0, "Start Date", normal_left)
            sheet.write(row, 1, f"{self.start_date.strftime('%d-%m-%Y')}", normal_left)
            sheet.write(row, 2, "End Date", normal_left)
            sheet.write(row, 3, f"{self.end_date.strftime('%d-%m-%Y')}", normal_left)
            row += 2

        if self.bill_type:
            sheet.write(row, 0, "Bill Type", normal_left)
            sheet.write(row, 1, f"{self.bill_type.capitalize().replace('_', ' ')}", normal_center)
            row += 2

        if self.vendor_ids:
            sheet.write(row, 0, "Vendor Name", normal_left)
            sheet.merge_range(row, 1, row, 6, ', '.join(vendor.name for vendor in self.vendor_ids), normal_left)
            row += 2

        if self.product_ids:
            sheet.write(row, 0, "Product Name", normal_left)
            sheet.merge_range(row, 1, row, 6, ', '.join(product.name for product in self.product_ids), normal_left)
            row += 2

        if self.category_ids:
            sheet.write(row, 0, "Category Name", normal_left)
            sheet.merge_range(row, 1, row, 6, ', '.join(category.name for category in self.category_ids), normal_left)
            row += 2

        if self.bill_ids:
            sheet.write(row, 0, "Bill", normal_left)
            sheet.merge_range(row, 1, row, 6, ', '.join(bill.name for bill in self.bill_ids), normal_left)
            row += 2

        # === Table Header ===
        for col, head in enumerate(headers):
            sheet.write(row, col, head, header_format)
        row += 1

        for product, vendors in datas.items():
            for vendor, lines in vendors.items():
                total_bill_qty = sum(l['bill_qty'] for l in lines)
                total_amount = sum(l['subtotal'] for l in lines)

                # Write each bill line
                for line in lines:
                    sheet.write(row, 0, product, normal_left)
                    sheet.write(row, 1, vendor, normal_left)
                    sheet.write(row, 2, line['bill_ref'], normal_center)
                    sheet.write(row, 3, line['bill_date'], normal_center)

                    if self.bill_type == "bill_detail":
                        sheet.write(row, 4, line['challan_no'], normal_center)
                        sheet.write(row, 5, line['challan_qty'], normal_right)
                        sheet.write(row, 6, line['bill_qty'], normal_right)
                        sheet.write(row, 7, line['unit_rate'], normal_right)
                        sheet.write(row, 8, line['subtotal'], normal_right)
                    else:
                        sheet.write(row, 4, line['bill_qty'], normal_right)
                        sheet.write(row, 5, line['unit_rate'], normal_right)
                        sheet.write(row, 6, line['subtotal'], normal_right)
                    row += 1

                # Subtotal row
                sheet.merge_range(row, 0, row, 3, "Subtotal", bold_right)
                if self.bill_type == "bill_detail":
                    sheet.write(row, 4, "", bold_right)
                    sheet.write(row, 5, "", bold_right)
                    sheet.write(row, 6, total_bill_qty, bold_right)
                    sheet.write(row, 7, "", bold_right)
                    sheet.write(row, 8, total_amount, bold_right)
                else:
                    sheet.write(row, 4, total_bill_qty, bold_right)
                    sheet.write(row, 5, "", bold_right)
                    sheet.write(row, 6, total_amount, bold_right)
                row += 2