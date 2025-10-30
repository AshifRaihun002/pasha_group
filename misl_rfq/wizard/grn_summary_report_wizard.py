import base64
import io
import xlsxwriter

from ..utils.get_error_details import raise_detailed_error as error_details

from odoo import models, fields, api, _
from odoo.exceptions import UserError

class GRNSummaryReportWizard(models.TransientModel):
    _name = 'grn.summary.report.wizard'
    _description = 'GRN Summary Report'

    date_from = fields.Date(string='From Date')
    date_to = fields.Date(string='To Date')
    vendor_id = fields.Many2one('res.partner', string='Vendor', domain=[('supplier_rank', '>', 0)])
    po_ids = fields.Many2many('purchase.order', string='Purchase Orders')
    product_ids = fields.Many2many('product.product', string='Products')
    company_id = fields.Many2one('res.company', string='Company', default=lambda self: self.env.company)

    def prepare_xls_data(self):
        """
            Collect and prepare data for GRN Summary XLSX report
            Returns:
                list of dicts -> [{
                    'product_id': product,
                    'po_number': 'PO0001',
                    'grn_number': 'IN/0001',
                    'po_qty': 300,
                    'received_qty': 200,
                    'uom': 'Kg',
                    'passed_qty': 190,
                    'failed_qty': 10,
                    'qc_status': 'Passed',
                }, ...]
            """
        self.ensure_one()
        try:
            StockPicking = self.env['stock.picking']
            QualityCheck = self.env['quality.check']

            domain = [
                ('picking_type_code', '=', 'incoming'),
                # ('state', '=', 'done')
            ]
            # Apply filters
            if self.date_from:
                domain.append(('scheduled_date', '>=', self.date_from))
            if self.date_to:
                domain.append(('scheduled_date', '<=', self.date_to))
            if self.vendor_id:
                domain.append(('partner_id', '=', self.vendor_id.id))
            if self.po_ids:
                domain.append(('purchase_id', 'in', self.po_ids.ids))
            if self.company_id:
                domain.append(('company_id', '=', self.company_id.id))

            pickings = StockPicking.search(domain)
            data_lines = []

            for picking in pickings:
                for move_line in picking.move_ids_without_package:
                    product = move_line.product_id
                    # Filter by product if given
                    if self.product_ids and product.id not in self.product_ids.ids:
                        continue

                    po_line = move_line.purchase_line_id
                    po_number = po_line.order_id.name if po_line else ''
                    po_qty = po_line.product_qty if po_line else 0.0
                    uom_name = move_line.product_uom.name or ''
                    received_qty = move_line.quantity or 0.0

                    # QC status (optional: you can extend based on your quality model)
                    qc_lines = QualityCheck.search([('picking_id', '=', picking.id), ('product_id', '=', product.id)])
                    passed_qty = sum(qc_lines.filtered(lambda q: q.quality_state == 'pass').mapped('qty_passed'))
                    failed_qty = sum(qc_lines.filtered(lambda q: q.quality_state == 'fail').mapped('qty_failed'))
                    qc_status = 'Passed'
                    if failed_qty > 0 and passed_qty > 0:
                        qc_status = 'Partially Passed'
                    elif failed_qty > 0 and passed_qty == 0:
                        qc_status = 'Failed'

                    data_lines.append({
                        'product_id': product,
                        'item_name': product.display_name,
                        'po_number': po_number,
                        'grn_number': picking.name,
                        'po_qty': po_qty,
                        'received_qty': received_qty,
                        'uom': uom_name,
                        'passed_qty': passed_qty,
                        'failed_qty': failed_qty,
                        'qc_status': qc_status,
                    })

            # Sort data by Product Name and PO Number
            data_lines.sort(key=lambda l: (l['item_name'], l['po_number']))

            # Group by product
            grouped_data = {}
            for line in data_lines:
                key = (line['product_id'].id, line['po_number'])
                grouped_data.setdefault(key, []).append(line)

            # Prepare summary for each product
            final_data = []
            sl_no = 1
            for (product_id, po_number), lines in grouped_data.items():
                for line in lines:
                    line['sl_no'] = sl_no
                    final_data.append(line)
                # Add summary row per product
                summary_row = {
                    'sl_no': '',
                    'item_name': f"Summary ({lines[0]['item_name']} - {po_number})",
                    'po_number': '',
                    'grn_number': '',
                    'po_qty': [l['po_qty'] for l in lines][0],
                    'received_qty': sum(l['received_qty'] for l in lines),
                    'uom': '',
                    'passed_qty': sum(l['passed_qty'] for l in lines),
                    'failed_qty': sum(l['failed_qty'] for l in lines),
                    'qc_status': '',
                }
                final_data.append(summary_row)
                sl_no += 1

            return final_data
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
            'name': f"{_('PO Summary Report')}",
            'datas': base64.encodebytes(output.getvalue())
        }])

        return {
            "type": "ir.actions.act_url",
            "url": f"/web/content/{attachment_id.id}",
            "target": "download",
        }

    def prepare_xlsx_report_sheet(self, workbook, data):
        """Generate XLSX sheet for GRN Summary Report"""

        sheet = workbook.add_worksheet("GRN Summary Report")

        # ====== Define Formats ======
        header_format = workbook.add_format({
            'bold': True, 'font_size': 11, 'align': 'center',
            'valign': 'vcenter', 'bg_color': '#4472C4', 'font_color': 'white',
            'border': 1
        })
        text_format = workbook.add_format({'font_size': 10, 'border': 1, 'valign': 'vcenter'})
        num_format = workbook.add_format({'font_size': 10, 'border': 1, 'valign': 'vcenter', 'align': 'right'})
        summary_format = workbook.add_format({
            'bold': True, 'font_size': 10, 'border': 1, 'bg_color': '#D9D9D9',
            'valign': 'vcenter'
        })
        title_format = workbook.add_format({
            'bold': True, 'font_size': 14, 'align': 'center', 'valign': 'vcenter'
        })

        # ====== Set Column Widths ======
        sheet.set_column('A:A', 5)  # Sl
        sheet.set_column('B:B', 25)  # Item Name
        sheet.set_column('C:C', 12)  # PO Number
        sheet.set_column('D:D', 12)  # GRN Number
        sheet.set_column('E:E', 10)  # PO Qty
        sheet.set_column('F:F', 12)  # Received Qty
        sheet.set_column('G:G', 8)  # Unit
        sheet.set_column('H:H', 12)  # Passed Qty
        sheet.set_column('I:I', 10)  # Failed Qty
        sheet.set_column('J:J', 12)  # QC Status

        # ====== Report Title ======
        sheet.merge_range('A1:J1', "GRN Summary Report", title_format)
        row = 2

        # ====== Header Row ======
        headers = [
            'Sl', 'Item Name', 'PO Number', 'GRN Number',
            'PO Qty', 'Received Qty', 'Unit',
            'Passed Qty', 'Failed Qty', 'QC Status'
        ]

        for col, header in enumerate(headers):
            sheet.write(row, col, header, header_format)
        row += 1

        # ====== Write Data ======
        current_product = None

        for line in data:
            # Handle summary row formatting
            if "Summary" in line['item_name']:
                sheet.write(row, 0, '', summary_format)
                sheet.write(row, 1, line['item_name'], summary_format)
                sheet.write(row, 2, '', summary_format)
                sheet.write(row, 3, '', summary_format)
                sheet.write_number(row, 4, line['po_qty'], summary_format)
                sheet.write_number(row, 5, line['received_qty'], summary_format)
                sheet.write(row, 6, '', summary_format)
                sheet.write_number(row, 7, line['passed_qty'], summary_format)
                sheet.write_number(row, 8, line['failed_qty'], summary_format)
                sheet.write(row, 9, '', summary_format)
                row += 1
                continue

            # Normal data rows
            sheet.write(row, 0, line.get('sl_no', ''), text_format)
            sheet.write(row, 1, line.get('item_name', ''), text_format)
            sheet.write(row, 2, line.get('po_number', ''), text_format)
            sheet.write(row, 3, line.get('grn_number', ''), text_format)
            sheet.write_number(row, 4, line.get('po_qty', 0.0), num_format)
            sheet.write_number(row, 5, line.get('received_qty', 0.0), num_format)
            sheet.write(row, 6, line.get('uom', ''), text_format)
            sheet.write_number(row, 7, line.get('passed_qty', 0.0), num_format)
            sheet.write_number(row, 8, line.get('failed_qty', 0.0), num_format)
            sheet.write(row, 9, line.get('qc_status', ''), text_format)
            row += 1
