import io
import base64
import xlsxwriter
import calendar
from datetime import datetime, timedelta

from odoo import models, fields, api, _


class MaterialRecPendingReportWizard(models.TransientModel):
    _name = 'material.receive.pending.report.wizard'
    _description = 'Material Receive & Pending Report'

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    vendor_ids = fields.Many2many('res.partner', sting='Supplier')
    product_ids = fields.Many2many('product.product', sting='Product')
    purchase_ids = fields.Many2many('purchase.order', string='Purchase Order')
    picking_ids = fields.Many2many('stock.picking', sting='Picking Ref')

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
            'name': f"Material_Receive_and_Pending_Report_{fields.Date.today()}.xlsx",
            'datas': base64.encodebytes(output.getvalue())
        })

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    # =======================
    # Data Collection Logic
    # =======================
    def get_report_data(self):
        """Fetch material receive and pending data based on filters."""
        domain = [('state', '=', 'done')]

        if self.start_date:
            domain.append(('date_done', '>=', self.start_date))
        if self.end_date:
            domain.append(('date_done', '<=', self.end_date))
        if self.vendor_ids:
            domain.append(('partner_id', 'in', self.vendor_ids.ids))
        if self.picking_ids:
            domain.append(('id', 'in', self.picking_ids.ids))
        if self.purchase_ids:
            domain.append(('purchase_id', 'in', self.purchase_ids.ids))

        pickings = self.env['stock.picking'].search(domain)
        datas = []

        for picking in pickings:
            for move in picking.move_ids_without_package:
                product = move.product_id
                po_line = move.purchase_line_id
                po = po_line.order_id if po_line else False
                po_name = po.name if po else "N/A"

                # Skip products not in selected filters
                if self.product_ids and product.id not in self.product_ids.ids:
                    continue

                po_qty = po_line.product_qty if po_line else 0.0
                total_received = po_line.qty_received if po_line else 0.0
                remaining_qty = po_qty - total_received if po_line else 0.0

                datas.append({
                    'po_name': po_name,
                    'item_name': product.display_name,
                    'challan_no': picking.name or '',
                    'receive_date': picking.date_done.strftime('%d-%m-%Y') if picking.date_done else '',
                    'receive_qty': move.quantity,
                    'uom': product.uom_id.name or '',
                    'po_qty': po_qty,
                    'total_received': total_received,
                    'remaining_qty': remaining_qty,
                })
        return datas

    # =======================
    # XLSX Report Generator
    # =======================

    def generate_xlsx_report(self, datas, sheet, workbook):
        # === Styles ===
        title_format = workbook.add_format({
            'bold': True, 'font_size': 15, 'align': 'center', 'valign': 'vcenter'
        })
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'border': 1, 'bg_color': '#C6E0B4'
        })
        normal_center = workbook.add_format({'align': 'center', 'border': 1})
        normal_right = workbook.add_format({'align': 'right', 'border': 1})
        normal_left = workbook.add_format({'align': 'left', 'border': 1})
        bold_center = workbook.add_format({'bold': True, 'align': 'center', 'border': 1})
        bold_right = workbook.add_format({'bold': True, 'align': 'right', 'border': 1})
        filter_format = workbook.add_format({'align': 'left', 'italic': True, 'font_color': '#555555'})

        # === Sheet Setup ===
        sheet.set_column('A:A', 25)  # Item Name
        sheet.set_column('B:B', 15)  # Challan No.
        sheet.set_column('C:C', 15)  # Receive Date
        sheet.set_column('D:D', 15)  # Receive Qty
        sheet.set_column('E:E', 10)  # UOM
        sheet.set_column('F:H', 15)  # PO Qty, Total Received, Remaining Qty

        company_name = self.env.company.name
        row = 0
        sheet.merge_range(row, 0, row, 7, company_name, title_format)
        row += 1
        sheet.merge_range(row, 0, row, 7, "Material Receive & Pending Report", title_format)
        row += 2

        # === Filters Summary ===
        filters = []
        if self.start_date:
            filters.append(f"Start Date: {self.start_date}")
        if self.end_date:
            filters.append(f"End Date: {self.end_date}")
        if self.vendor_ids:
            filters.append("Vendors: " + ", ".join(self.vendor_ids.mapped('name')))
        if self.purchase_ids:
            filters.append("POs: " + ", ".join(self.purchase_ids.mapped('name')))
        if self.product_ids:
            filters.append("Products: " + ", ".join(self.product_ids.mapped('name')))

        for f in filters:
            sheet.merge_range(row, 0, row, 7, f, filter_format)
            row += 1
        if filters:
            row += 1

        # === Headers ===
        headers = ["Item Name", "Challan No.", "Receive Date", "Receive Qty", "UOM",
                   "PO Qty", "Total Received", "Remaining Qty"]
        for col, head in enumerate(headers):
            sheet.write(row, col, head, header_format)
        row += 1

        # === Group data PO-wise ===
        po_groups = {}
        for rec in datas:
            po_name = rec.get('po_name', 'Unknown PO')
            po_groups.setdefault(po_name, []).append(rec)

        for po_name, po_lines in po_groups.items():
            sheet.merge_range(row, 0, row, 7, f"Purchase Order: {po_name}", bold_center)
            row += 1

            product_groups = {}
            for rec in po_lines:
                product_groups.setdefault(rec['item_name'], []).append(rec)

            for product_name, product_lines in product_groups.items():
                po_qty = product_lines[0].get('po_qty', 0)
                total_received = product_lines[0].get('total_received', 0)
                remaining_qty = product_lines[0].get('remaining_qty', 0)

                start_row = row
                for line in product_lines:
                    sheet.write(row, 0, line['item_name'], normal_left)
                    sheet.write(row, 1, line['challan_no'], normal_center)
                    sheet.write(row, 2, str(line['receive_date']), normal_center)
                    sheet.write(row, 3, line['receive_qty'], normal_right)
                    sheet.write(row, 4, line['uom'], normal_center)
                    row += 1
                end_row = row - 1

                # Merge totals for same product
                if end_row > start_row:
                    sheet.merge_range(start_row, 5, end_row, 5, po_qty, bold_center)
                    sheet.merge_range(start_row, 6, end_row, 6, total_received, bold_center)
                    sheet.merge_range(start_row, 7, end_row, 7, remaining_qty, bold_center)
                else:
                    sheet.write(start_row, 5, po_qty, bold_center)
                    sheet.write(start_row, 6, total_received, bold_center)
                    sheet.write(start_row, 7, remaining_qty, bold_center)

            row += 2

