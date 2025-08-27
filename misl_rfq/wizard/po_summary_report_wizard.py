import base64
import io, sys, os
import xlsxwriter


from odoo import models, fields, api, _
from odoo.exceptions import UserError

class TenderReportWizard(models.TransientModel):
    _name = 'po.summary.report.wizard'
    _description = 'Purchase Order Summary Report'

    # Field to select multiple Purchase Order
    po_ids = fields.Many2many('purchase.order', string='Select PO')

    def prepare_xls_data(self):
        try:
            PurchaseOrder = self.env['purchase.order']
            if not self.po_ids:
                raise UserError(_("Please select at least one PO."))

            domain = [('id', 'in', self.po_ids.ids)]
            po_odj_list = PurchaseOrder.search(domain, order='id desc')
            return po_odj_list
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            raise ValueError(exc_type, fname, exc_tb.tb_lineno)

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
            worksheet = workbook.add_worksheet('PO Summary')

            # Add headers
            headers = ['PO No.', 'Supplier Name', 'Date', 'Amount (BDT)', 'Delivery Status', 'Remarks']

            worksheet.merge_range(0, 0, 1, len(headers)-1, 'PO Summary Report', self._header_format(workbook))
            for col_num, header in enumerate(headers):
                worksheet.write(2, col_num, header, self._title_format(workbook))

            # Add data rows
            row = 3
            for po in data:
                worksheet.write(row, 0, po.name)  # PO No.
                worksheet.write(row, 1, po.partner_id.name)  # Supplier Name
                worksheet.write(row, 2, po.date_order.strftime('%d-%b-%Y') if po.date_order else '')  # Date
                worksheet.write(row, 3, po.amount_total)  # Amount (BDT)
                worksheet.write(row, 4, po.receipt_status)  # Delivery Status
                # Remarks - Check delivery status and calculate remaining quantity if necessary
                remarks = self._get_remarks_based_on_po_received_date(po)
                worksheet.write(row, 5, remarks)

                row += 1
        except Exception as e:
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            raise ValueError(exc_type, fname, exc_tb.tb_lineno)

    def _get_remarks_based_on_po_received_date(self, po):
        try:
            total_qty = sum(line.product_qty for line in po.order_line)
            delivered_qty = sum(line.qty_received for line in po.order_line)
            remaining_qty = total_qty - delivered_qty

            # Get actual delivery completion date from related pickings
            date_done = False
            if po.picking_ids:
                done_pickings = po.picking_ids.filtered(lambda p: p.state == 'done')
                if done_pickings:
                    date_done = max(done_pickings.mapped('date_done'))  # latest done picking date

            if date_done and po.date_planned:
                if date_done.date() <= po.date_planned.date():
                    remarks = "On time"
                else:
                    remarks = "Late delivery"
            else:
                if remaining_qty == total_qty:
                    remarks = "Not delivered"
                elif 0 < remaining_qty < total_qty:
                    remarks = f"{remaining_qty} units pending (2nd lot pending)"
                else:
                    remarks = "Delivered, waiting for completion record"

            return remarks

        except Exception as e:
            import sys, os
            exc_type, exc_obj, exc_tb = sys.exc_info()
            fname = os.path.split(exc_tb.tb_frame.f_code.co_filename)[1]
            raise ValueError(f"Error: {exc_type.__name__} in {fname} at line {exc_tb.tb_lineno} → {e}")


